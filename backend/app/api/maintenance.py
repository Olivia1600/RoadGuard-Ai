from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.database.session import get_db
from app.models import (
    MaintenanceStatusHistory,
    MaintenanceTask,
    RepairRecord,
    RoadReport,
    User,
)
from app.schemas.schemas import (
    MaintenanceAssign,
    MaintenanceStatusUpdate,
    MaintenanceTaskCreate,
    MaintenanceTaskOut,
    MaintenanceVerify,
)
from app.services.notification_service import create_notification, record_audit_log
from app.services.storage_service import save_image_upload

router = APIRouter(prefix="/api/maintenance", tags=["Maintenance Management"])

WORKFLOW_STAGES = [
    "REPORTED",
    "INSPECTED",
    "APPROVED",
    "ASSIGNED",
    "IN_PROGRESS",
    "REPAIRED",
    "VERIFIED",
    "CLOSED",
]


@router.post("", response_model=MaintenanceTaskOut, status_code=status.HTTP_201_CREATED)
def create_maintenance_task(
    payload: MaintenanceTaskCreate,
    db: Session = Depends(get_db),
    staff: User = Depends(require_roles("officer", "admin")),
):
    report = db.query(RoadReport).filter(RoadReport.id == payload.report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Road report not found.")
    if payload.priority not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
        raise HTTPException(status_code=400, detail="Invalid priority.")

    initial_status = "ASSIGNED" if payload.assigned_team_name else "INSPECTED"
    now = datetime.now(timezone.utc)
    task = MaintenanceTask(
        report_id=report.id,
        assigned_team_id=payload.assigned_team_id,
        assigned_team_name=payload.assigned_team_name,
        priority=payload.priority,
        status=initial_status,
        work_description=payload.work_description,
        assigned_at=now if payload.assigned_team_name else None,
        expected_completion=payload.expected_completion,
        created_by_id=staff.id,
    )
    db.add(task)
    report.damage_status = initial_status
    db.flush()

    db.add(
        MaintenanceStatusHistory(
            maintenance_task_id=task.id,
            from_status="REPORTED",
            to_status=initial_status,
            changed_by_id=staff.id,
            notes="Maintenance task created.",
        )
    )
    db.commit()
    db.refresh(task)

    create_notification(
        db,
        report.reporter_id,
        "Maintenance Task Created",
        f"Maintenance task #{task.id} created for your report '{report.title}'.",
        link=f"/maintenance/{task.id}",
    )
    record_audit_log(db, staff.id, "MAINTENANCE_CREATED", "maintenance_task", task.id)
    return task


@router.get("")
def list_maintenance_tasks(
    status_filter: Optional[str] = Query(None, alias="status"),
    priority: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(MaintenanceTask)
    if status_filter:
        q = q.filter(MaintenanceTask.status == status_filter)
    if priority:
        q = q.filter(MaintenanceTask.priority == priority)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            (MaintenanceTask.assigned_team_name.ilike(like))
            | (MaintenanceTask.work_description.ilike(like))
        )

    total = q.count()
    tasks = (
        q.order_by(MaintenanceTask.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = []
    for t in tasks:
        data = MaintenanceTaskOut.model_validate(t).model_dump()
        data["report"] = {
            "id": t.report.id,
            "title": t.report.title,
            "road_name": t.report.road_name,
            "severity_estimate": t.report.severity_estimate,
            "primary_category": t.report.primary_category,
            "image_path": t.report.image_path,
        }
        items.append(data)

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/{task_id}")
def get_maintenance_task(
    task_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    task = db.query(MaintenanceTask).filter(MaintenanceTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Maintenance task not found.")
    data = MaintenanceTaskOut.model_validate(task).model_dump()
    data["report"] = {
        "id": task.report.id,
        "title": task.report.title,
        "description": task.report.description,
        "road_name": task.report.road_name,
        "latitude": task.report.latitude,
        "longitude": task.report.longitude,
        "image_path": task.report.image_path,
        "annotated_image_path": task.report.annotated_image_path,
        "primary_category": task.report.primary_category,
        "severity_estimate": task.report.severity_estimate,
    }
    return data


@router.put("/{task_id}/status", response_model=MaintenanceTaskOut)
def update_task_status(
    task_id: int,
    payload: MaintenanceStatusUpdate,
    db: Session = Depends(get_db),
    staff: User = Depends(require_roles("officer", "admin")),
):
    if payload.status not in WORKFLOW_STAGES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of {WORKFLOW_STAGES}")
    task = db.query(MaintenanceTask).filter(MaintenanceTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Maintenance task not found.")

    old_status = task.status
    task.status = payload.status
    if payload.status in {"REPAIRED", "VERIFIED", "CLOSED"} and task.completed_at is None:
        task.completed_at = datetime.now(timezone.utc)
    if task.report:
        task.report.damage_status = payload.status

    db.add(
        MaintenanceStatusHistory(
            maintenance_task_id=task.id,
            from_status=old_status,
            to_status=payload.status,
            changed_by_id=staff.id,
            notes=payload.notes,
        )
    )
    db.commit()
    db.refresh(task)

    if task.report:
        create_notification(
            db,
            task.report.reporter_id,
            "Repair Status Updated",
            f"Maintenance task #{task.id} moved from {old_status} to {payload.status}.",
            link=f"/maintenance/{task.id}",
        )
    record_audit_log(
        db,
        staff.id,
        "MAINTENANCE_STATUS_UPDATED",
        "maintenance_task",
        task.id,
        {"from": old_status, "to": payload.status},
    )
    return task


@router.post("/{task_id}/assign", response_model=MaintenanceTaskOut)
def assign_team(
    task_id: int,
    payload: MaintenanceAssign,
    db: Session = Depends(get_db),
    staff: User = Depends(require_roles("officer", "admin")),
):
    task = db.query(MaintenanceTask).filter(MaintenanceTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Maintenance task not found.")

    old_status = task.status
    task.assigned_team_id = payload.assigned_team_id
    task.assigned_team_name = payload.assigned_team_name
    task.assigned_at = datetime.now(timezone.utc)
    if payload.expected_completion:
        task.expected_completion = payload.expected_completion
    if task.status in {"REPORTED", "INSPECTED", "APPROVED"}:
        task.status = "ASSIGNED"
        if task.report:
            task.report.damage_status = "ASSIGNED"

    db.add(
        MaintenanceStatusHistory(
            maintenance_task_id=task.id,
            from_status=old_status,
            to_status=task.status,
            changed_by_id=staff.id,
            notes=payload.notes or f"Assigned to {payload.assigned_team_name}",
        )
    )
    db.commit()
    db.refresh(task)
    record_audit_log(
        db, staff.id, "TEAM_ASSIGNED", "maintenance_task", task.id, {"team": payload.assigned_team_name}
    )
    return task


@router.post("/{task_id}/repair-evidence")
async def upload_repair_evidence(
    task_id: int,
    remarks: Optional[str] = Form(None),
    after_image: UploadFile = File(...),
    db: Session = Depends(get_db),
    staff: User = Depends(require_roles("officer", "admin")),
):
    task = db.query(MaintenanceTask).filter(MaintenanceTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Maintenance task not found.")

    after_rel, _ = await save_image_upload(after_image, subdir="uploads")
    rec = RepairRecord(
        maintenance_task_id=task.id,
        before_image_path=task.report.image_path if task.report else None,
        after_image_path=after_rel,
        inspector_id=staff.id,
        verification_status="PENDING",
        remarks=remarks,
    )
    db.add(rec)

    old_status = task.status
    task.status = "REPAIRED"
    task.completed_at = datetime.now(timezone.utc)
    if task.report:
        task.report.damage_status = "REPAIRED"

    db.add(
        MaintenanceStatusHistory(
            maintenance_task_id=task.id,
            from_status=old_status,
            to_status="REPAIRED",
            changed_by_id=staff.id,
            notes="Repair evidence uploaded.",
        )
    )
    db.commit()
    db.refresh(rec)
    record_audit_log(db, staff.id, "REPAIR_EVIDENCE_UPLOADED", "maintenance_task", task.id)
    return rec


@router.post("/{task_id}/verify")
def verify_repair(
    task_id: int,
    payload: MaintenanceVerify,
    db: Session = Depends(get_db),
    staff: User = Depends(require_roles("officer", "admin")),
):
    task = db.query(MaintenanceTask).filter(MaintenanceTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Maintenance task not found.")
    if payload.verification_status not in {"VERIFIED", "REJECTED"}:
        raise HTTPException(status_code=400, detail="verification_status must be VERIFIED or REJECTED.")

    latest_rec = (
        db.query(RepairRecord)
        .filter(RepairRecord.maintenance_task_id == task.id)
        .order_by(RepairRecord.created_at.desc())
        .first()
    )
    if latest_rec:
        latest_rec.verification_status = payload.verification_status
        latest_rec.inspector_id = staff.id
        if payload.remarks:
            latest_rec.remarks = payload.remarks

    old_status = task.status
    new_status = "VERIFIED" if payload.verification_status == "VERIFIED" else "IN_PROGRESS"
    task.status = new_status
    if task.report:
        task.report.damage_status = new_status

    db.add(
        MaintenanceStatusHistory(
            maintenance_task_id=task.id,
            from_status=old_status,
            to_status=new_status,
            changed_by_id=staff.id,
            notes=payload.remarks or f"Verification: {payload.verification_status}",
        )
    )
    db.commit()
    if task.report:
        create_notification(
            db,
            task.report.reporter_id,
            "Repair Verification Completed",
            f"Repair for '{task.report.title}' was {payload.verification_status}.",
            link=f"/maintenance/{task.id}",
        )
    record_audit_log(
        db,
        staff.id,
        "REPAIR_VERIFIED",
        "maintenance_task",
        task.id,
        {"verification": payload.verification_status},
    )
    return {"task_id": task.id, "status": task.status, "verification_status": payload.verification_status}
