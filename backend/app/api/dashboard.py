from __future__ import annotations

from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models import DamageDetection, MaintenanceTask, RoadReport, User

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/public-stats")
def public_stats(db: Session = Depends(get_db)):
    total_reports = db.query(func.count(RoadReport.id)).scalar() or 0
    total_detections = db.query(func.count(DamageDetection.id)).scalar() or 0
    completed_repairs = (
        db.query(func.count(MaintenanceTask.id))
        .filter(MaintenanceTask.status.in_(["REPAIRED", "VERIFIED", "CLOSED"]))
        .scalar()
        or 0
    )
    active_users = db.query(func.count(User.id)).filter(User.is_active == True).scalar() or 0
    return {
        "total_reports": total_reports,
        "total_detections": total_detections,
        "completed_repairs": completed_repairs,
        "active_users": active_users,
    }


@router.get("/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    total_reports = db.query(func.count(RoadReport.id)).scalar() or 0
    total_potholes = (
        db.query(func.count(DamageDetection.id))
        .filter(DamageDetection.damage_category == "pothole")
        .scalar()
        or 0
    )
    total_cracks = (
        db.query(func.count(DamageDetection.id))
        .filter(
            DamageDetection.damage_category.in_(
                ["longitudinal_crack", "transverse_crack", "alligator_crack"]
            )
        )
        .scalar()
        or 0
    )
    critical_damage = (
        db.query(func.count(RoadReport.id))
        .filter(RoadReport.severity_estimate == "CRITICAL")
        .scalar()
        or 0
    )
    pending_inspections = (
        db.query(func.count(RoadReport.id))
        .filter(RoadReport.damage_status == "REPORTED")
        .scalar()
        or 0
    )
    repairs_in_progress = (
        db.query(func.count(MaintenanceTask.id))
        .filter(MaintenanceTask.status.in_(["APPROVED", "ASSIGNED", "IN_PROGRESS"]))
        .scalar()
        or 0
    )
    completed_repairs = (
        db.query(func.count(MaintenanceTask.id))
        .filter(MaintenanceTask.status.in_(["REPAIRED", "VERIFIED", "CLOSED"]))
        .scalar()
        or 0
    )

    recent_reports = (
        db.query(RoadReport)
        .order_by(RoadReport.created_at.desc())
        .limit(8)
        .all()
    )

    # Average repair resolution time (hours) for completed tasks
    completed_tasks = (
        db.query(MaintenanceTask)
        .filter(MaintenanceTask.completed_at.isnot(None))
        .all()
    )
    avg_resolution_hours = None
    if completed_tasks:
        hours = [
            (t.completed_at - t.created_at).total_seconds() / 3600.0
            for t in completed_tasks
            if t.completed_at and t.created_at
        ]
        if hours:
            avg_resolution_hours = round(sum(hours) / len(hours), 1)

    return {
        "total_reports": total_reports,
        "total_potholes": total_potholes,
        "total_cracks": total_cracks,
        "critical_damage": critical_damage,
        "pending_inspections": pending_inspections,
        "repairs_in_progress": repairs_in_progress,
        "completed_repairs": completed_repairs,
        "avg_resolution_hours": avg_resolution_hours,
        "recent_activity": [
            {
                "id": r.id,
                "title": r.title,
                "road_name": r.road_name,
                "category": r.primary_category,
                "severity": r.severity_estimate,
                "status": r.damage_status,
                "created_at": r.created_at.isoformat(),
            }
            for r in recent_reports
        ],
    }


@router.get("/trends")
def dashboard_trends(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    reports = db.query(RoadReport).order_by(RoadReport.created_at.asc()).all()
    monthly = defaultdict(lambda: {"month": "", "reports": 0, "critical": 0, "repaired": 0})
    for r in reports:
        key = r.created_at.strftime("%Y-%m")
        monthly[key]["month"] = key
        monthly[key]["reports"] += 1
        if r.severity_estimate == "CRITICAL":
            monthly[key]["critical"] += 1
        if r.damage_status in {"REPAIRED", "VERIFIED", "CLOSED"}:
            monthly[key]["repaired"] += 1
    return list(monthly.values())


@router.get("/damage-distribution")
def damage_distribution(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = (
        db.query(DamageDetection.damage_category, func.count(DamageDetection.id))
        .group_by(DamageDetection.damage_category)
        .all()
    )
    if not rows:
        # Fallback to report primary_category if no bounding-box detections yet
        rows = (
            db.query(RoadReport.primary_category, func.count(RoadReport.id))
            .filter(RoadReport.primary_category.isnot(None))
            .group_by(RoadReport.primary_category)
            .all()
        )
    return [{"category": cat or "unclassified", "count": count} for cat, count in rows]


@router.get("/severity-distribution")
def severity_distribution(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = (
        db.query(RoadReport.severity_estimate, func.count(RoadReport.id))
        .group_by(RoadReport.severity_estimate)
        .all()
    )
    return [{"severity": sev, "count": count} for sev, count in rows]
