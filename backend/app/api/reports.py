from __future__ import annotations

import csv
import io
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, StreamingResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.ai.detector import detector
from app.core.deps import get_current_user, require_roles
from app.core.config import settings
from app.database.session import get_db
from app.models import DamageDetection, DuplicateReport, MaintenanceTask, ModelVersion, RoadReport, User
from app.schemas.schemas import RoadReportOut, RoadReportUpdate
from app.services.advisory_service import build_post_detection_advisory
from app.services.duplicate_service import find_potential_duplicates
from app.services.notification_service import create_notification, notify_officers_and_admins, record_audit_log
from app.services.storage_service import extract_exif_gps, resolve_storage_path, save_image_upload

router = APIRouter(prefix="/api/reports", tags=["Road Reports"])


RESOLVED_STATUSES = {"REPAIRED", "VERIFIED", "CLOSED", "RESOLVED"}


def _serialize_report(r: RoadReport) -> dict:
    data = RoadReportOut.model_validate(r).model_dump()
    data["reporter_name"] = r.reporter.full_name if r.reporter else None
    is_resolved = r.damage_status in RESOLVED_STATUSES
    data["is_resolved"] = is_resolved
    data["resolution_label"] = "RESOLVED" if is_resolved else "UNRESOLVED"
    det_list = data.get("detections") or []
    if not det_list and r.primary_category:
        det_list = [{"damage_category": r.primary_category}]
    data["advisory"] = build_post_detection_advisory(
        det_list,
        r.severity_estimate,
        uncertainty_flagged=r.uncertainty_flagged,
        image_quality=(r.inference_metadata or {}).get("image_quality") if isinstance(r.inference_metadata, dict) else None,
    )
    return data


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_report(
    title: str = Form(...),
    description: Optional[str] = Form(None),
    road_name: Optional[str] = Form(None),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    primary_category: Optional[str] = Form(None),
    extract_exif: bool = Form(False),
    run_ai: bool = Form(True),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    image_rel: Optional[str] = None
    phash: Optional[str] = None
    annotated_rel: Optional[str] = None
    exif_gps = None

    if image is not None:
        image_rel, phash = await save_image_upload(image, subdir="uploads")
        if extract_exif and (latitude is None or longitude is None):
            exif_gps = extract_exif_gps(resolve_storage_path(image_rel))
            if exif_gps:
                latitude, longitude = exif_gps

    report = RoadReport(
        reporter_id=current_user.id,
        title=title.strip(),
        description=description,
        road_name=road_name,
        latitude=latitude,
        longitude=longitude,
        image_path=image_rel,
        image_phash=phash,
        primary_category=primary_category,
        damage_status="REPORTED",
        inference_status="PENDING",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    if image_rel and run_ai:
        img_full = resolve_storage_path(image_rel)
        out_name = f"annotated_{img_full.stem}.jpg"
        out_full = settings.storage_root / "processed" / out_name
        inf_res = detector.predict_image(img_full, output_annotated_path=out_full)

        report.inference_status = inf_res.status
        report.uncertainty_flagged = inf_res.uncertainty_flagged
        report.inference_metadata = {
            "model_available": inf_res.model_available,
            "latency_ms": inf_res.inference_latency_ms,
            "image_quality": inf_res.image_quality,
            "message": inf_res.message,
            "setup_instructions": inf_res.setup_instructions,
        }
        if inf_res.annotated_path:
            annotated_rel = f"processed/{inf_res.annotated_path}"
            report.annotated_image_path = annotated_rel

        active_model = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
        if inf_res.detections:
            sev_order = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
            best_det = max(inf_res.detections, key=lambda d: (sev_order.get(d.severity, 0), d.confidence))
            if not report.primary_category:
                report.primary_category = best_det.damage_category
            report.severity_estimate = best_det.severity
            report.severity_score = best_det.severity_score

            for det in inf_res.detections:
                db.add(
                    DamageDetection(
                        report_id=report.id,
                        model_version_id=active_model.id if active_model else None,
                        damage_category=det.damage_category,
                        confidence=det.confidence,
                        bounding_box=det.bounding_box,
                        severity=det.severity,
                        is_uncertain=det.is_uncertain,
                    )
                )
        db.commit()
        db.refresh(report)

    duplicates = find_potential_duplicates(db, report)
    create_notification(
        db,
        current_user.id,
        "Road Report Submitted",
        f"Your report '{report.title}' (#{report.id}) has been recorded.",
        link=f"/reports/{report.id}",
    )
    if report.severity_estimate == "CRITICAL":
        notify_officers_and_admins(
            db,
            "Critical Road Damage Reported",
            f"Report #{report.id} ({report.road_name or 'Unspecified road'}) flagged as CRITICAL.",
            link=f"/reports/{report.id}",
        )
    record_audit_log(db, current_user.id, "REPORT_CREATED", "road_report", report.id)

    res = _serialize_report(report)
    res["potential_duplicates_count"] = len(duplicates)
    res["exif_gps_extracted"] = exif_gps is not None
    return res


@router.get("")
def list_reports(
    search: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    category: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    mine_only: bool = Query(False),
    sort_by: str = Query("created_at"),
    sort_dir: str = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(RoadReport)
    if mine_only:
        q = q.filter(RoadReport.reporter_id == current_user.id)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            (RoadReport.title.ilike(like))
            | (RoadReport.road_name.ilike(like))
            | (RoadReport.description.ilike(like))
        )
    if status_filter:
        q = q.filter(RoadReport.damage_status == status_filter)
    if category:
        q = q.filter(RoadReport.primary_category == category)
    if severity:
        q = q.filter(RoadReport.severity_estimate == severity)

    sort_col = getattr(RoadReport, sort_by, RoadReport.created_at)
    q = q.order_by(sort_col.desc() if sort_dir == "desc" else sort_col.asc())

    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [_serialize_report(r) for r in items],
    }


@router.get("/export/csv")
def export_reports_csv(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "officer")),
):
    reports = db.query(RoadReport).order_by(RoadReport.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["ID", "Title", "Road Name", "Category", "Severity", "Status", "Latitude", "Longitude", "Created At"]
    )
    for r in reports:
        writer.writerow([
            r.id,
            r.title,
            r.road_name or "",
            r.primary_category or "",
            r.severity_estimate,
            r.damage_status,
            r.latitude if r.latitude is not None else "",
            r.longitude if r.longitude is not None else "",
            r.created_at.isoformat(),
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=roadguard_reports.csv"},
    )


@router.get("/export/pdf")
def export_reports_pdf(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "officer")),
):
    reports = db.query(RoadReport).order_by(RoadReport.created_at.desc()).limit(100).all()
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    width, height = letter
    y = height - 50
    c.setFont("Helvetica-Bold", 15)
    c.drawString(40, y, "RoadGuard AI - Road Damage Summary Report")
    y -= 24
    c.setFont("Helvetica", 9)
    c.drawString(40, y, f"Total exported records: {len(reports)}")
    y -= 22

    for r in reports:
        if y < 60:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 9)
        line = (
            f"#{r.id} | {r.title[:35]} | {r.primary_category or 'N/A'} | "
            f"Sev: {r.severity_estimate} | Status: {r.damage_status} | "
            f"Road: {(r.road_name or 'N/A')[:25]}"
        )
        c.drawString(40, y, line)
        y -= 15

    c.save()
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=roadguard_reports.pdf"},
    )


@router.get("/{report_id}")
def get_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(RoadReport).filter(RoadReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    data = _serialize_report(report)
    if current_user.role == "citizen" and report.reporter_id != current_user.id:
        data["reporter_name"] = "Citizen Reporter"

    dups = (
        db.query(DuplicateReport)
        .filter(
            (DuplicateReport.primary_report_id == report_id)
            | (DuplicateReport.duplicate_report_id == report_id)
        )
        .all()
    )
    tasks = db.query(MaintenanceTask).filter(MaintenanceTask.report_id == report_id).all()
    data["duplicates"] = [
        {
            "id": d.id,
            "primary_report_id": d.primary_report_id,
            "duplicate_report_id": d.duplicate_report_id,
            "similarity_score": d.similarity_score,
            "distance_meters": d.distance_meters,
            "review_status": d.review_status,
        }
        for d in dups
    ]
    data["maintenance_tasks"] = [
        {
            "id": t.id,
            "status": t.status,
            "priority": t.priority,
            "assigned_team_name": t.assigned_team_name,
            "expected_completion": t.expected_completion.isoformat() if t.expected_completion else None,
        }
        for t in tasks
    ]
    return data


@router.put("/{report_id}")
def update_report(
    report_id: int,
    payload: RoadReportUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(RoadReport).filter(RoadReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    is_staff = current_user.role in {"officer", "admin"}
    if not is_staff and report.reporter_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this report.")

    if payload.title is not None:
        report.title = payload.title.strip()
    if payload.description is not None:
        report.description = payload.description
    if payload.road_name is not None:
        report.road_name = payload.road_name
    if payload.latitude is not None:
        report.latitude = payload.latitude
    if payload.longitude is not None:
        report.longitude = payload.longitude

    if payload.feedback_rating is not None:
        report.feedback_rating = payload.feedback_rating
    if payload.feedback_comment is not None:
        report.feedback_comment = payload.feedback_comment

    if is_staff:
        if payload.primary_category is not None:
            report.primary_category = payload.primary_category
        if payload.severity_estimate is not None:
            if payload.severity_estimate not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
                raise HTTPException(status_code=400, detail="Invalid severity level.")
            report.severity_estimate = payload.severity_estimate
            report.severity_overridden = True
        if payload.damage_status is not None:
            report.damage_status = payload.damage_status
            if payload.damage_status == "INSPECTED":
                report.uncertainty_flagged = False

    db.commit()
    db.refresh(report)
    record_audit_log(db, current_user.id, "REPORT_UPDATED", "road_report", report.id)
    return _serialize_report(report)


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(RoadReport).filter(RoadReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    if current_user.role != "admin" and not (
        report.reporter_id == current_user.id and report.damage_status == "REPORTED"
    ):
        raise HTTPException(status_code=403, detail="Not authorized to delete this report.")
    db.delete(report)
    db.commit()
    record_audit_log(db, current_user.id, "REPORT_DELETED", "road_report", report_id)
