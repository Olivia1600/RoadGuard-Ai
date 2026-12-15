from __future__ import annotations

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.database.session import get_db
from app.models import DamageCategory, ModelExperiment, ModelVersion, User
from app.schemas.schemas import (
    ModelExperimentCreate,
    ModelExperimentOut,
    ModelVersionOut,
)

router = APIRouter(prefix="/api/research", tags=["Research & Evaluation"])


@router.get("/categories")
def list_damage_categories(db: Session = Depends(get_db)):
    cats = db.query(DamageCategory).order_by(DamageCategory.id.asc()).all()
    return [
        {
            "id": c.id,
            "code": c.code,
            "name": c.name,
            "description": c.description,
            "severity_weight": c.severity_weight,
            "repair_guidance": c.repair_guidance,
        }
        for c in cats
    ]


@router.get("/models", response_model=List[ModelVersionOut])
def list_models(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return db.query(ModelVersion).order_by(ModelVersion.created_at.desc()).all()


@router.get("/experiments", response_model=List[ModelExperimentOut])
def list_experiments(
    model_version_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(ModelExperiment)
    if model_version_id is not None:
        q = q.filter(ModelExperiment.model_version_id == model_version_id)
    return q.order_by(ModelExperiment.experiment_date.desc()).all()


@router.get("/metrics")
def get_research_metrics(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    experiments = db.query(ModelExperiment).order_by(ModelExperiment.experiment_date.desc()).all()
    models = db.query(ModelVersion).all()
    model_map = {m.id: f"{m.model_name} ({m.version})" for m in models}
    return {
        "total_experiments": len(experiments),
        "has_sample_demo_data": any(e.is_sample_demo for e in experiments),
        "comparison": [
            {
                "id": e.id,
                "model_label": model_map.get(e.model_version_id, f"Model #{e.model_version_id}"),
                "experiment_type": e.experiment_type,
                "precision": e.precision,
                "recall": e.recall,
                "f1_score": e.f1_score,
                "map50": e.map50,
                "map50_95": e.map50_95,
                "inference_latency": e.inference_latency,
                "is_sample_demo": e.is_sample_demo,
                "configuration": e.configuration,
                "confusion_matrix": e.confusion_matrix,
                "notes": e.notes,
                "experiment_date": e.experiment_date.isoformat(),
            }
            for e in experiments
        ],
    }


@router.post("/experiments", response_model=ModelExperimentOut, status_code=201)
def create_experiment(
    payload: ModelExperimentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "officer")),
):
    mv = db.query(ModelVersion).filter(ModelVersion.id == payload.model_version_id).first()
    if not mv:
        raise HTTPException(status_code=404, detail="Model version not found.")
    exp = ModelExperiment(**payload.model_dump())
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp
