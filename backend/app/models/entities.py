from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(30), default="citizen", index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    preferences: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    reports: Mapped[list["RoadReport"]] = relationship("RoadReport", back_populates="reporter")
    notifications: Mapped[list["Notification"]] = relationship("Notification", back_populates="user")


class DamageCategory(Base):
    __tablename__ = "damage_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity_weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    repair_guidance: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class RoadReport(Base):
    __tablename__ = "road_reports"
    __table_args__ = (
        Index("ix_road_reports_geo", "latitude", "longitude"),
        Index("ix_road_reports_status_created", "damage_status", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reporter_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    road_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    image_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    annotated_image_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    video_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    annotated_video_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    image_phash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    primary_category: Mapped[Optional[str]] = mapped_column(String(60), nullable=True, index=True)
    severity_estimate: Mapped[str] = mapped_column(String(20), default="LOW", index=True, nullable=False)
    severity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    severity_overridden: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    damage_status: Mapped[str] = mapped_column(String(30), default="REPORTED", index=True, nullable=False)
    uncertainty_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    inference_status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False)
    inference_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    feedback_rating: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    feedback_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    reporter: Mapped["User"] = relationship("User", back_populates="reports")
    detections: Mapped[list["DamageDetection"]] = relationship(
        "DamageDetection", back_populates="report", cascade="all, delete-orphan"
    )
    maintenance_tasks: Mapped[list["MaintenanceTask"]] = relationship(
        "MaintenanceTask", back_populates="report", cascade="all, delete-orphan"
    )


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    dataset_name: Mapped[str] = mapped_column(String(120), nullable=False)
    weights_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    experiments: Mapped[list["ModelExperiment"]] = relationship(
        "ModelExperiment", back_populates="model_version", cascade="all, delete-orphan"
    )


class DamageDetection(Base):
    __tablename__ = "damage_detections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("road_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    model_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey("model_versions.id"), nullable=True)
    damage_category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    bounding_box: Mapped[dict] = mapped_column(JSON, nullable=False)  # {x1, y1, x2, y2, width, height}
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    is_uncertain: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    frame_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    track_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    report: Mapped["RoadReport"] = relationship("RoadReport", back_populates="detections")


class DuplicateReport(Base):
    __tablename__ = "duplicate_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    primary_report_id: Mapped[int] = mapped_column(ForeignKey("road_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    duplicate_report_id: Mapped[int] = mapped_column(ForeignKey("road_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    distance_meters: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    review_status: Mapped[str] = mapped_column(String(30), default="PENDING", index=True, nullable=False)
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class MaintenanceTask(Base):
    __tablename__ = "maintenance_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("road_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_team_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    assigned_team_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="REPORTED", index=True, nullable=False)
    work_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expected_completion: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    report: Mapped["RoadReport"] = relationship("RoadReport", back_populates="maintenance_tasks")
    repair_records: Mapped[list["RepairRecord"]] = relationship(
        "RepairRecord", back_populates="maintenance_task", cascade="all, delete-orphan"
    )
    status_history: Mapped[list["MaintenanceStatusHistory"]] = relationship(
        "MaintenanceStatusHistory", back_populates="maintenance_task", cascade="all, delete-orphan"
    )


class MaintenanceStatusHistory(Base):
    __tablename__ = "maintenance_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    maintenance_task_id: Mapped[int] = mapped_column(
        ForeignKey("maintenance_tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_status: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    to_status: Mapped[str] = mapped_column(String(30), nullable=False)
    changed_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    maintenance_task: Mapped["MaintenanceTask"] = relationship("MaintenanceTask", back_populates="status_history")


class RepairRecord(Base):
    __tablename__ = "repair_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    maintenance_task_id: Mapped[int] = mapped_column(
        ForeignKey("maintenance_tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    before_image_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    after_image_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    inspector_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False)
    remarks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    maintenance_task: Mapped["MaintenanceTask"] = relationship("MaintenanceTask", back_populates="repair_records")


class ModelExperiment(Base):
    __tablename__ = "model_experiments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    model_version_id: Mapped[int] = mapped_column(
        ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    configuration: Mapped[dict] = mapped_column(JSON, nullable=False)
    experiment_type: Mapped[str] = mapped_column(String(60), default="baseline", nullable=False)
    precision: Mapped[float] = mapped_column(Float, nullable=False)
    recall: Mapped[float] = mapped_column(Float, nullable=False)
    f1_score: Mapped[float] = mapped_column(Float, nullable=False)
    map50: Mapped[float] = mapped_column(Float, nullable=False)
    map50_95: Mapped[float] = mapped_column(Float, nullable=False)
    inference_latency: Mapped[float] = mapped_column(Float, nullable=False)  # ms
    confusion_matrix: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    is_sample_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    experiment_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    model_version: Mapped["ModelVersion"] = relationship("ModelVersion", back_populates="experiments")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    link: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="notifications")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
