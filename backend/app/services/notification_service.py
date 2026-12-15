from __future__ import annotations

from typing import Any, Optional
from sqlalchemy.orm import Session

from app.models import AuditLog, Notification, User


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    link: Optional[str] = None,
) -> Notification:
    notif = Notification(user_id=user_id, title=title, message=message, link=link)
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif


def notify_officers_and_admins(
    db: Session,
    title: str,
    message: str,
    link: Optional[str] = None,
) -> None:
    staff = db.query(User).filter(User.role.in_(["officer", "admin"]), User.is_active == True).all()
    for user in staff:
        db.add(Notification(user_id=user.id, title=title, message=message, link=link))
    db.commit()


def record_audit_log(
    db: Session,
    user_id: Optional[int],
    action: str,
    entity_type: str,
    entity_id: Optional[int] = None,
    details: Optional[dict[str, Any]] = None,
) -> None:
    log = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
    )
    db.add(log)
    db.commit()
