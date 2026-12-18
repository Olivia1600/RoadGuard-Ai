from __future__ import annotations

import base64
from typing import List, Optional
import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.ai.detector import detector
from app.core.config import settings
from app.core.deps import get_current_user
from app.core.security import decode_token
from app.database.session import get_db
from app.models import DamageDetection, ModelVersion, RoadReport, User
from app.services.advisory_service import build_post_detection_advisory
from app.services.storage_service import resolve_storage_path, save_image_upload, save_video_upload

router = APIRouter(tags=["AI Detection"])


def _persist_detection_report(
    db: Session,
    user: User,
    title: str,
    image_rel: Optional[str],
    video_rel: Optional[str],
    phash: Optional[str],
    inf_res,
    annotated_rel: Optional[str],
) -> RoadReport:
    sev_order = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
    primary_cat = None
    sev_est = "LOW"
    sev_score = 0.0
    if inf_res.detections:
        best = max(inf_res.detections, key=lambda d: (sev_order.get(d.severity, 0), d.confidence))
        primary_cat = best.damage_category
        sev_est = best.severity
        sev_score = best.severity_score

    report = RoadReport(
        reporter_id=user.id,
        title=title,
        image_path=image_rel,
        annotated_image_path=annotated_rel if image_rel else None,
        video_path=video_rel,
        annotated_video_path=annotated_rel if video_rel else None,
        image_phash=phash,
        primary_category=primary_cat,
        severity_estimate=sev_est,
        severity_score=sev_score,
        damage_status="REPORTED",
        uncertainty_flagged=inf_res.uncertainty_flagged,
        inference_status=inf_res.status,
        inference_metadata={
            "model_available": inf_res.model_available,
            "latency_ms": inf_res.inference_latency_ms,
            "image_quality": inf_res.image_quality,
            "detection_matrix": inf_res.detection_matrix,
            "message": inf_res.message,
            "setup_instructions": inf_res.setup_instructions,
        },
    )
    db.add(report)
    db.flush()

    active_model = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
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
                frame_index=det.frame_index,
                track_id=det.track_id,
            )
        )
    db.commit()
    db.refresh(report)
    return report


@router.get("/api/detection/model-status")
def model_status(db: Session = Depends(get_db)):
    status = detector.get_status()
    active_mv = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
    status["active_model_name"] = active_mv.model_name if active_mv else "Unconfigured"
    status["active_model_version"] = active_mv.version if active_mv else None
    return status


@router.get("/api/detection/sample-images")
def list_sample_images():
    from pathlib import Path
    sample_dir = Path(__file__).resolve().parents[3] / "ml" / "datasets" / "pothole_kaggle" / "images" / "val"
    if not sample_dir.exists():
        return []
    files = sorted([p.name for p in sample_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}])[:4]
    return [
        {"filename": name, "label": f"Sample Road Photo #{i + 1}", "url": f"/api/detection/sample-image/{name}"}
        for i, name in enumerate(files)
    ]


@router.get("/api/detection/sample-image/{filename}")
def get_sample_image(filename: str):
    from pathlib import Path
    sample_dir = (Path(__file__).resolve().parents[3] / "ml" / "datasets" / "pothole_kaggle" / "images" / "val").resolve()
    target = (sample_dir / Path(filename).name).resolve()
    if not str(target).startswith(str(sample_dir)) or not target.exists():
        raise HTTPException(status_code=404, detail="Sample image not found.")
    return FileResponse(target)


@router.post("/api/detection/image")
async def detect_image(
    file: UploadFile = File(...),
    conf_threshold: float = Form(0.25),
    title: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    image_rel, phash = await save_image_upload(file, subdir="uploads")
    img_full = resolve_storage_path(image_rel)
    out_name = f"annotated_{img_full.stem}.jpg"
    out_full = settings.storage_root / "processed" / out_name

    inf_res = detector.predict_image(img_full, output_annotated_path=out_full, conf_threshold=conf_threshold)
    annotated_rel = f"processed/{inf_res.annotated_path}" if inf_res.annotated_path else None

    report = _persist_detection_report(
        db,
        current_user,
        title or f"Image Detection ({file.filename})",
        image_rel,
        None,
        phash,
        inf_res,
        annotated_rel,
    )

    det_list = [
        {
            "damage_category": d.damage_category,
            "confidence": d.confidence,
            "bounding_box": d.bounding_box,
            "severity": d.severity,
            "severity_score": d.severity_score,
            "severity_metrics": d.severity_metrics,
            "is_uncertain": d.is_uncertain,
        }
        for d in inf_res.detections
    ]
    advisory = build_post_detection_advisory(
        det_list,
        report.severity_estimate,
        uncertainty_flagged=inf_res.uncertainty_flagged,
        image_quality=inf_res.image_quality,
    )

    return {
        "report_id": report.id,
        "model_available": inf_res.model_available,
        "status": inf_res.status,
        "message": inf_res.message,
        "setup_instructions": inf_res.setup_instructions,
        "inference_latency_ms": inf_res.inference_latency_ms,
        "uncertainty_flagged": inf_res.uncertainty_flagged,
        "image_quality": inf_res.image_quality,
        "detection_matrix": inf_res.detection_matrix,
        "image_path": report.image_path,
        "annotated_image_path": report.annotated_image_path,
        "severity_estimate": report.severity_estimate,
        "detections": det_list,
        "advisory": advisory,
    }


@router.post("/api/detection/batch")
async def detect_batch(
    files: List[UploadFile] = File(...),
    conf_threshold: float = Form(0.25),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = []
    for f in files[:10]:
        image_rel, phash = await save_image_upload(f, subdir="uploads")
        img_full = resolve_storage_path(image_rel)
        out_name = f"annotated_{img_full.stem}.jpg"
        out_full = settings.storage_root / "processed" / out_name
        inf_res = detector.predict_image(img_full, output_annotated_path=out_full, conf_threshold=conf_threshold)
        annotated_rel = f"processed/{inf_res.annotated_path}" if inf_res.annotated_path else None
        report = _persist_detection_report(
            db,
            current_user,
            f"Batch Detection ({f.filename})",
            image_rel,
            None,
            phash,
            inf_res,
            annotated_rel,
        )
        results.append(
            {
                "report_id": report.id,
                "filename": f.filename,
                "status": inf_res.status,
                "model_available": inf_res.model_available,
                "detection_count": len(inf_res.detections),
                "severity_estimate": report.severity_estimate,
                "annotated_image_path": report.annotated_image_path,
            }
        )
    return {"processed": len(results), "results": results}


@router.post("/api/detection/video")
async def detect_video(
    file: UploadFile = File(...),
    sample_rate_fps: float = Form(2.0),
    conf_threshold: float = Form(0.25),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    video_rel = await save_video_upload(file, subdir="uploads")
    vid_full = resolve_storage_path(video_rel)
    out_name = f"annotated_{vid_full.stem}.mp4"
    out_full = settings.storage_root / "processed" / out_name

    inf_res = detector.predict_video(
        vid_full,
        out_full,
        sample_rate_fps=sample_rate_fps,
        conf_threshold=conf_threshold,
    )
    annotated_rel = f"processed/{inf_res.annotated_path}" if inf_res.annotated_path else None

    report = _persist_detection_report(
        db,
        current_user,
        f"Video Detection ({file.filename})",
        None,
        video_rel,
        None,
        inf_res,
        annotated_rel,
    )
    return {
        "report_id": report.id,
        "model_available": inf_res.model_available,
        "status": inf_res.status,
        "message": inf_res.message,
        "setup_instructions": inf_res.setup_instructions,
        "inference_latency_ms": inf_res.inference_latency_ms,
        "video_path": report.video_path,
        "annotated_video_path": report.annotated_video_path,
        "unique_detections_count": len(inf_res.detections),
        "detections": [
            {
                "damage_category": d.damage_category,
                "confidence": d.confidence,
                "severity": d.severity,
                "frame_index": d.frame_index,
                "track_id": d.track_id,
            }
            for d in inf_res.detections
        ],
    }


@router.get("/api/detection/{report_id}")
@router.get("/api/detection/{report_id}/result")
def get_detection_result(
    report_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    report = db.query(RoadReport).filter(RoadReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Detection record not found.")
    return {
        "report_id": report.id,
        "inference_status": report.inference_status,
        "inference_metadata": report.inference_metadata,
        "uncertainty_flagged": report.uncertainty_flagged,
        "severity_estimate": report.severity_estimate,
        "image_path": report.image_path,
        "annotated_image_path": report.annotated_image_path,
        "video_path": report.video_path,
        "annotated_video_path": report.annotated_video_path,
        "detections": [
            {
                "id": d.id,
                "damage_category": d.damage_category,
                "confidence": d.confidence,
                "bounding_box": d.bounding_box,
                "severity": d.severity,
                "is_uncertain": d.is_uncertain,
                "frame_index": d.frame_index,
                "track_id": d.track_id,
            }
            for d in report.detections
        ],
    }


@router.get("/api/detection/{report_id}/annotated-image")
def get_annotated_image(report_id: int, db: Session = Depends(get_db)):
    report = db.query(RoadReport).filter(RoadReport.id == report_id).first()
    if not report or not report.annotated_image_path:
        raise HTTPException(status_code=404, detail="Annotated image not available.")
    path = resolve_storage_path(report.annotated_image_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk.")
    return FileResponse(path)


@router.get("/api/detection/{report_id}/annotated-video")
def get_annotated_video(report_id: int, db: Session = Depends(get_db)):
    report = db.query(RoadReport).filter(RoadReport.id == report_id).first()
    if not report or not report.annotated_video_path:
        raise HTTPException(status_code=404, detail="Annotated video not available.")
    path = resolve_storage_path(report.annotated_video_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk.")
    return FileResponse(path, media_type="video/mp4")


@router.websocket("/ws/detection/live")
async def live_detection_ws(websocket: WebSocket):
    await websocket.accept()
    token = websocket.query_params.get("token")
    if not token or not decode_token(token):
        await websocket.send_json({"status": "ERROR", "message": "Authentication required."})
        await websocket.close(code=1008)
        return

    status_info = detector.get_status()
    if not status_info["model_available"]:
        await websocket.send_json(
            {
                "status": "MODEL_UNCONFIGURED",
                "model_available": False,
                "message": "Road damage YOLO weights are not configured. Live inference disabled.",
                "setup_instructions": status_info["setup_instructions"],
            }
        )

    try:
        while True:
            payload = await websocket.receive_json()
            frame_b64 = payload.get("frame")
            conf = float(payload.get("conf_threshold", settings.AI_CONFIDENCE_THRESHOLD))
            if not frame_b64:
                continue
            if "," in frame_b64:
                frame_b64 = frame_b64.split(",", 1)[1]
            raw = base64.b64decode(frame_b64)
            arr = np.frombuffer(raw, np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if frame is None:
                await websocket.send_json({"status": "ERROR", "message": "Invalid frame data."})
                continue

            res = detector.predict_frame_array(frame, conf_threshold=conf)
            det_list = [
                {
                    "damage_category": d.damage_category,
                    "confidence": d.confidence,
                    "bounding_box": d.bounding_box,
                    "severity": d.severity,
                    "severity_score": d.severity_score,
                    "severity_metrics": d.severity_metrics,
                    "is_uncertain": d.is_uncertain,
                }
                for d in res.detections
            ]
            sev_order = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
            top_sev = (
                max(det_list, key=lambda x: (sev_order.get(x["severity"], 0), x["confidence"]))["severity"]
                if det_list
                else "LOW"
            )
            advisory = build_post_detection_advisory(
                det_list,
                top_sev,
                uncertainty_flagged=res.uncertainty_flagged,
                image_quality=res.image_quality,
            )
            await websocket.send_json(
                {
                    "status": res.status,
                    "model_available": res.model_available,
                    "latency_ms": res.inference_latency_ms,
                    "message": res.message,
                    "frame_width": frame.shape[1],
                    "frame_height": frame.shape[0],
                    "detection_matrix": res.detection_matrix,
                    "detections": det_list,
                    "advisory": advisory,
                }
            )
    except WebSocketDisconnect:
        pass
