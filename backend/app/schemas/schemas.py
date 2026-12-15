from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth & Users ---
class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=30)
    password: str = Field(..., min_length=8, max_length=128)
    # Safe role restriction: public registration only allows citizen by default
    role: Optional[str] = "citizen"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    phone: Optional[str] = Field(None, max_length=30)
    preferences: Optional[dict[str, Any]] = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    phone: Optional[str]
    role: str
    is_active: bool
    preferences: Optional[dict[str, Any]] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Detections & Reports ---
class DamageDetectionOut(BaseModel):
    id: int
    report_id: int
    model_version_id: Optional[int]
    damage_category: str
    confidence: float
    bounding_box: dict[str, Any]
    severity: str
    is_uncertain: bool
    frame_index: Optional[int] = None
    track_id: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class RoadReportCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: Optional[str] = None
    road_name: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    primary_category: Optional[str] = None


class RoadReportUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=200)
    description: Optional[str] = None
    road_name: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    primary_category: Optional[str] = None
    severity_estimate: Optional[str] = None
    damage_status: Optional[str] = None
    feedback_rating: Optional[int] = Field(None, ge=1, le=5)
    feedback_comment: Optional[str] = None


class RoadReportOut(BaseModel):
    id: int
    reporter_id: int
    reporter_name: Optional[str] = None
    title: str
    description: Optional[str]
    road_name: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    image_path: Optional[str]
    annotated_image_path: Optional[str]
    video_path: Optional[str]
    annotated_video_path: Optional[str]
    primary_category: Optional[str]
    severity_estimate: str
    severity_score: float
    severity_overridden: bool
    damage_status: str
    uncertainty_flagged: bool
    inference_status: str
    inference_metadata: Optional[dict[str, Any]] = None
    feedback_rating: Optional[int] = None
    feedback_comment: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    detections: list[DamageDetectionOut] = []

    model_config = {"from_attributes": True}


# --- Duplicates ---
class DuplicateCheckRequest(BaseModel):
    report_id: int
    radius_meters: float = Field(150.0, ge=10, le=5000)


class DuplicateReportOut(BaseModel):
    id: int
    primary_report_id: int
    duplicate_report_id: int
    similarity_score: float
    distance_meters: Optional[float]
    review_status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Maintenance ---
class MaintenanceTaskCreate(BaseModel):
    report_id: int
    assigned_team_id: Optional[str] = None
    assigned_team_name: Optional[str] = None
    priority: str = "MEDIUM"
    work_description: Optional[str] = None
    expected_completion: Optional[datetime] = None


class MaintenanceStatusUpdate(BaseModel):
    status: str
    notes: Optional[str] = None


class MaintenanceAssign(BaseModel):
    assigned_team_id: str
    assigned_team_name: str
    expected_completion: Optional[datetime] = None
    notes: Optional[str] = None


class MaintenanceVerify(BaseModel):
    verification_status: str  # VERIFIED or REJECTED
    remarks: Optional[str] = None


class RepairRecordOut(BaseModel):
    id: int
    maintenance_task_id: int
    before_image_path: Optional[str]
    after_image_path: Optional[str]
    inspector_id: Optional[int]
    verification_status: str
    remarks: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class MaintenanceStatusHistoryOut(BaseModel):
    id: int
    from_status: Optional[str]
    to_status: str
    changed_by_id: Optional[int]
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class MaintenanceTaskOut(BaseModel):
    id: int
    report_id: int
    assigned_team_id: Optional[str]
    assigned_team_name: Optional[str]
    priority: str
    status: str
    work_description: Optional[str]
    assigned_at: Optional[datetime]
    expected_completion: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    repair_records: list[RepairRecordOut] = []
    status_history: list[MaintenanceStatusHistoryOut] = []

    model_config = {"from_attributes": True}


# --- Research ---
class ModelVersionOut(BaseModel):
    id: int
    model_name: str
    version: str
    dataset_name: str
    weights_path: Optional[str]
    is_active: bool
    description: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class ModelExperimentCreate(BaseModel):
    model_version_id: int
    configuration: dict[str, Any]
    experiment_type: str = "baseline"
    precision: float = Field(..., ge=0, le=1)
    recall: float = Field(..., ge=0, le=1)
    f1_score: float = Field(..., ge=0, le=1)
    map50: float = Field(..., ge=0, le=1)
    map50_95: float = Field(..., ge=0, le=1)
    inference_latency: float = Field(..., gt=0)
    confusion_matrix: Optional[list[list[int]]] = None
    is_sample_demo: bool = False
    notes: Optional[str] = None


class ModelExperimentOut(BaseModel):
    id: int
    model_version_id: int
    configuration: dict[str, Any]
    experiment_type: str
    precision: float
    recall: float
    f1_score: float
    map50: float
    map50_95: float
    inference_latency: float
    confusion_matrix: Optional[list[list[int]]]
    is_sample_demo: bool
    notes: Optional[str]
    experiment_date: datetime

    model_config = {"from_attributes": True}


# --- Notifications ---
class NotificationOut(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    link: Optional[str]
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}
