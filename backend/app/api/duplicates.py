from __future__ import annotations

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.database.session import get_db
from app.models import DuplicateReport, RoadReport, User
from app.schemas.schemas import DuplicateCheckRequest, DuplicateReportOut
from app.services.duplicate_service import find_potential_duplicates
from app.services.notification_service import record_audit_log

router = APIRouter(prefix="/api/duplicates", tags=["Duplicate Detection"])


@router.post("/check", response_model=List[DuplicateReportOut])
def check_duplicates(
    payload: DuplicateCheckRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    report = db.query(RoadReport).filter(RoadReport.id == payload.report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    find_potential_duplicates(db, report, radius_meters=payload.radius_meters)
    return (
        db.query(DuplicateReport)
        .filter(
            (DuplicateReport.primary_report_id == payload.report_id)
            | (DuplicateReport.duplicate_report_id == payload.report_id)
        )
        .all()
    )


@router.get("/{report_id}", response_model=List[DuplicateReportOut])
def get_report_duplicates(
    report_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return (
        db.query(DuplicateReport)
        .filter(
            (DuplicateReport.primary_report_id == report_id)
            | (DuplicateReport.duplicate_report_id == report_id)
        )
        .all()
    )


@router.post("/{dup_id}/confirm", response_model=DuplicateReportOut)
def confirm_duplicate(
    dup_id: int,
    db: Session = Depends(get_db),
    officer: User = Depends(require_roles("officer", "admin")),
):
    dup = db.query(DuplicateReport).filter(DuplicateReport.id == dup_id).first()
    if not dup:
        raise HTTPException(status_code=404, detail="Duplicate candidate not found.")
    dup.review_status = "CONFIRMED_MERGED"
    dup.reviewed_by_id = officer.id
    dup_report = db.query(RoadReport).filter(RoadReport.id == dup.duplicate_report_id).first()
    if dup_report:
        dup_report.damage_status = "MERGED_DUPLICATE"
    db.commit()
    db.refresh(dup)
    record_audit_log(
        db,
        officer.id,
        "DUPLICATE_MERGED",
        "duplicate_report",
        dup.id,
        {"primary_id": dup.primary_report_id, "duplicate_id": dup.duplicate_report_id},
    )
    return dup


@router.post("/{dup_id}/reject", response_model=DuplicateReportOut)
def reject_duplicate(
    dup_id: int,
    db: Session = Depends(get_db),
    officer: User = Depends(require_roles("officer", "admin")),
):
    dup = db.query(DuplicateReport).filter(DuplicateReport.id == dup_id).first()
    if not dup:
        raise HTTPException(status_code=404, detail="Duplicate candidate not found.")
    dup.review_status = "REJECTED"
    dup.reviewed_by_id = officer.id
    db.commit()
    db.refresh(dup)
    record_audit_log(db, officer.id, "DUPLICATE_REJECTED", "duplicate_report", dup.id)
    return dup
