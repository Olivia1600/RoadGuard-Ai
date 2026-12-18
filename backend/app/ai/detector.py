from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
import cv2
import numpy as np

from app.core.config import settings
from app.services.severity_service import (
    build_detection_matrix_summary,
    compute_region_visual_metrics,
    estimate_visual_severity,
)

# Standard RDD2022-compatible road damage class mapping
RDD_CLASS_MAP: Dict[int, str] = {
    0: "longitudinal_crack",
    1: "transverse_crack",
    2: "alligator_crack",
    3: "pothole",
    4: "other_deterioration",
}

UNCERTAINTY_CONFIDENCE_THRESHOLD = 0.45


@dataclass
class DetectionItem:
    damage_category: str
    confidence: float
    bounding_box: Dict[str, float]
    severity: str
    severity_score: float
    is_uncertain: bool
    severity_metrics: Dict[str, Any] = field(default_factory=dict)
    frame_index: Optional[int] = None
    track_id: Optional[int] = None


@dataclass
class InferenceResult:
    model_available: bool
    status: str  # COMPLETED, MODEL_UNCONFIGURED, ERROR
    detections: List[DetectionItem] = field(default_factory=list)
    annotated_path: Optional[str] = None
    inference_latency_ms: float = 0.0
    uncertainty_flagged: bool = False
    image_quality: Dict[str, Any] = field(default_factory=dict)
    detection_matrix: Dict[str, Any] = field(default_factory=dict)
    message: str = ""
    setup_instructions: Optional[str] = None


def assess_image_quality(img_bgr: np.ndarray) -> Dict[str, Any]:
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    mean_brightness = float(np.mean(gray))
    h, w = img_bgr.shape[:2]
    return {
        "width": int(w),
        "height": int(h),
        "blur_variance": round(blur_var, 2),
        "is_blurry": blur_var < 60.0,
        "mean_brightness": round(mean_brightness, 2),
        "is_low_light": mean_brightness < 55.0,
    }


def _normalize_label(raw_name: str, cls_id: int) -> str:
    name = raw_name.strip().lower().replace(" ", "_")
    aliases = {
        "d00": "longitudinal_crack",
        "d10": "transverse_crack",
        "d20": "alligator_crack",
        "d40": "pothole",
        "potholes": "pothole",
        "pothole": "pothole",
        "longitudinal_crack": "longitudinal_crack",
        "transverse_crack": "transverse_crack",
        "alligator_crack": "alligator_crack",
        "repair": "other_deterioration",
        "other": "other_deterioration",
    }
    return aliases.get(name, RDD_CLASS_MAP.get(cls_id, "other_deterioration"))


def _iou(a: Dict[str, float], b: Dict[str, float]) -> float:
    ix1 = max(a["x1"], b["x1"])
    iy1 = max(a["y1"], b["y1"])
    ix2 = min(a["x2"], b["x2"])
    iy2 = min(a["y2"], b["y2"])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0:
        return 0.0
    area_a = max(1.0, (a["x2"] - a["x1"]) * (a["y2"] - a["y1"]))
    area_b = max(1.0, (b["x2"] - b["x1"]) * (b["y2"] - b["y1"]))
    return inter / (area_a + area_b - inter)


def _enhance_contrast_clahe(img_bgr: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    cl = clahe.apply(l_chan)
    return cv2.cvtColor(cv2.merge((cl, a_chan, b_chan)), cv2.COLOR_LAB2BGR)


def draw_detections_on_frame(frame: np.ndarray, detections: List[DetectionItem]) -> np.ndarray:
    annotated = frame.copy()
    color_map = {
        "CRITICAL": (38, 38, 220),   # Red (BGR)
        "HIGH": (22, 115, 249),      # Orange
        "MEDIUM": (11, 158, 245),    # Amber
        "LOW": (94, 197, 34),        # Green
    }
    for idx, det in enumerate(detections, start=1):
        box = det.bounding_box
        x1, y1, x2, y2 = int(box["x1"]), int(box["y1"]), int(box["x2"]), int(box["y2"])
        color = color_map.get(det.severity, (245, 158, 11))
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        prefix = f"#{det.track_id}" if det.track_id is not None else f"#{idx}"
        tag = f"{prefix} {det.damage_category.replace('_', ' ')} {det.confidence:.0%} [{det.severity}]"
        if det.is_uncertain:
            tag += " ?"
        (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
        cv2.rectangle(annotated, (x1, max(0, y1 - th - 8)), (x1 + tw + 6, y1), color, -1)
        cv2.putText(
            annotated,
            tag,
            (x1 + 3, max(12, y1 - 4)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
    return annotated


class RoadDamageDetector:
    def __init__(self, weights_path: Optional[str] = None) -> None:
        self.weights_path = weights_path or settings.AI_MODEL_WEIGHTS_PATH
        self._model = None
        self._load_error: Optional[str] = None

    def is_configured(self) -> bool:
        if not self.weights_path:
            return False
        p = Path(self.weights_path)
        return p.exists() and p.is_file()

    def get_status(self) -> Dict[str, Any]:
        configured = self.is_configured()
        ultralytics_installed = False
        try:
            import ultralytics  # noqa: F401
            ultralytics_installed = True
        except ImportError:
            ultralytics_installed = False

        return {
            "model_available": configured and ultralytics_installed,
            "weights_configured": configured,
            "weights_path": self.weights_path or None,
            "ultralytics_installed": ultralytics_installed,
            "confidence_threshold": settings.AI_CONFIDENCE_THRESHOLD,
            "device": settings.AI_DEVICE,
            "setup_instructions": None
            if (configured and ultralytics_installed)
            else (
                "No trained road damage YOLO weights are configured. "
                "Train a model using ml/scripts/train.py on RDD2022 (or place a trained .pt file) "
                "and set AI_MODEL_WEIGHTS_PATH in .env."
            ),
        }

    def _ensure_model(self) -> Tuple[bool, Optional[str]]:
        if not self.is_configured():
            return False, (
                "Road damage YOLO weights not found. Set AI_MODEL_WEIGHTS_PATH to a trained "
                "road-damage .pt file (see ml/scripts/train.py and docs/model_training.md)."
            )
        if self._model is not None:
            return True, None
        try:
            from ultralytics import YOLO
            self._model = YOLO(self.weights_path)
            return True, None
        except Exception as exc:
            self._load_error = str(exc)
            return False, f"Failed to load YOLO weights: {exc}"

    def _extract_detections(
        self,
        img_bgr: np.ndarray,
        yolo_results,
        quality: Dict[str, Any],
    ) -> List[DetectionItem]:
        h, w = img_bgr.shape[:2]
        img_area = float(max(1, h * w))
        items: List[DetectionItem] = []

        if not yolo_results:
            return items
        res = yolo_results[0]
        names = res.names or {}
        if res.boxes is None:
            return items

        for box in res.boxes:
            x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]
            score = float(box.conf[0].item())
            cls_id = int(box.cls[0].item())
            category = _normalize_label(str(names.get(cls_id, "")), cls_id)
            box_area = max(0.0, (x2 - x1) * (y2 - y1))
            region_metrics = compute_region_visual_metrics(img_bgr, x1, y1, x2, y2)
            sev_label, sev_score, _, metrics_matrix = estimate_visual_severity(
                category,
                box_area / img_area,
                score,
                darkness_contrast=region_metrics["darkness_contrast"],
                edge_roughness=region_metrics["edge_roughness"],
            )
            is_uncertain = score < UNCERTAINTY_CONFIDENCE_THRESHOLD or quality.get("is_blurry", False)
            items.append(
                DetectionItem(
                    damage_category=category,
                    confidence=round(score, 4),
                    bounding_box={
                        "x1": round(x1, 1),
                        "y1": round(y1, 1),
                        "x2": round(x2, 1),
                        "y2": round(y2, 1),
                        "width": round(x2 - x1, 1),
                        "height": round(y2 - y1, 1),
                    },
                    severity=sev_label,
                    severity_score=sev_score,
                    is_uncertain=is_uncertain,
                    severity_metrics=metrics_matrix,
                )
            )
        return items

    def _merge_detections(
        self,
        primary: List[DetectionItem],
        secondary: List[DetectionItem],
        iou_thresh: float = 0.45,
    ) -> List[DetectionItem]:
        merged = list(primary)
        for cand in secondary:
            if not any(_iou(cand.bounding_box, ex.bounding_box) >= iou_thresh for ex in merged):
                merged.append(cand)
        merged.sort(key=lambda d: d.severity_score, reverse=True)
        return merged

    def predict_image(
        self,
        image_path: Path,
        output_annotated_path: Optional[Path] = None,
        conf_threshold: Optional[float] = None,
    ) -> InferenceResult:
        img = cv2.imread(str(image_path))
        if img is None:
            return InferenceResult(
                model_available=False,
                status="ERROR",
                message="Could not decode image file.",
            )

        quality = assess_image_quality(img)
        ready, err = self._ensure_model()
        if not ready:
            return InferenceResult(
                model_available=False,
                status="MODEL_UNCONFIGURED",
                image_quality=quality,
                message="Model weights not configured. No detections fabricated.",
                setup_instructions=err,
            )

        # Use sensitive threshold (default 0.18 if user left default 0.25) + multi-pass CLAHE to catch smaller potholes
        raw_conf = conf_threshold if conf_threshold is not None else settings.AI_CONFIDENCE_THRESHOLD
        effective_conf = min(raw_conf, 0.18) if abs(raw_conf - 0.25) < 1e-6 else raw_conf

        t0 = time.perf_counter()
        res_primary = self._model.predict(
            source=img,
            conf=effective_conf,
            iou=0.55,
            imgsz=640,
            max_det=100,
            device=settings.AI_DEVICE,
            verbose=False,
        )
        dets_primary = self._extract_detections(img, res_primary, quality)

        # Second pass on CLAHE contrast-enhanced image to recover low-contrast / shadowed / smaller potholes
        clahe_img = _enhance_contrast_clahe(img)
        res_clahe = self._model.predict(
            source=clahe_img,
            conf=max(0.15, effective_conf),
            iou=0.55,
            imgsz=640,
            max_det=100,
            device=settings.AI_DEVICE,
            verbose=False,
        )
        dets_clahe = self._extract_detections(img, res_clahe, quality)
        detections = self._merge_detections(dets_primary, dets_clahe, iou_thresh=0.45)

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        any_uncertain = any(d.is_uncertain for d in detections)

        annotated_rel: Optional[str] = None
        if output_annotated_path is not None:
            output_annotated_path.parent.mkdir(parents=True, exist_ok=True)
            annotated_img = draw_detections_on_frame(img, detections)
            cv2.imwrite(str(output_annotated_path), annotated_img)
            annotated_rel = output_annotated_path.name

        matrix = build_detection_matrix_summary(
            [
                {
                    "severity": d.severity,
                    "confidence": d.confidence,
                    "severity_metrics": d.severity_metrics,
                }
                for d in detections
            ]
        )

        return InferenceResult(
            model_available=True,
            status="COMPLETED",
            detections=detections,
            annotated_path=annotated_rel,
            inference_latency_ms=latency_ms,
            uncertainty_flagged=any_uncertain,
            image_quality=quality,
            detection_matrix=matrix,
            message=f"Detected {len(detections)} road damage region(s) in {latency_ms} ms.",
        )

    def predict_frame_array(
        self,
        frame_bgr: np.ndarray,
        conf_threshold: Optional[float] = None,
    ) -> InferenceResult:
        ready, err = self._ensure_model()
        if not ready:
            return InferenceResult(
                model_available=False,
                status="MODEL_UNCONFIGURED",
                message="Model weights not configured.",
                setup_instructions=err,
            )

        raw_conf = conf_threshold if conf_threshold is not None else settings.AI_CONFIDENCE_THRESHOLD
        effective_conf = min(raw_conf, 0.18) if abs(raw_conf - 0.25) < 1e-6 else raw_conf
        quality = assess_image_quality(frame_bgr)

        t0 = time.perf_counter()
        results = self._model.predict(
            source=frame_bgr,
            conf=effective_conf,
            iou=0.55,
            imgsz=640,
            max_det=100,
            device=settings.AI_DEVICE,
            verbose=False,
        )
        detections = self._extract_detections(frame_bgr, results, quality)
        detections.sort(key=lambda d: d.severity_score, reverse=True)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        matrix = build_detection_matrix_summary(
            [
                {
                    "severity": d.severity,
                    "confidence": d.confidence,
                    "severity_metrics": d.severity_metrics,
                }
                for d in detections
            ]
        )

        return InferenceResult(
            model_available=True,
            status="COMPLETED",
            detections=detections,
            inference_latency_ms=latency_ms,
            uncertainty_flagged=any(d.is_uncertain for d in detections),
            image_quality=quality,
            detection_matrix=matrix,
            message=f"Detected {len(detections)} defect(s) in frame.",
        )

    def predict_video(
        self,
        video_path: Path,
        output_video_path: Path,
        sample_rate_fps: float = 2.0,
        conf_threshold: Optional[float] = None,
        progress_cb: Optional[Callable[[int], None]] = None,
    ) -> InferenceResult:
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            return InferenceResult(
                model_available=False,
                status="ERROR",
                message="Could not open uploaded video file.",
            )

        ready, err = self._ensure_model()
        if not ready:
            cap.release()
            return InferenceResult(
                model_available=False,
                status="MODEL_UNCONFIGURED",
                message="Model weights not configured. Video saved without fabricated detections.",
                setup_instructions=err,
            )

        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
        step = max(1, int(round(fps / max(0.5, sample_rate_fps))))

        output_video_path.parent.mkdir(parents=True, exist_ok=True)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(output_video_path), fourcc, fps, (width, height))

        active_tracks: List[Dict[str, Any]] = []
        next_track_id = 1
        unique_detections: List[DetectionItem] = []
        last_frame_dets: List[DetectionItem] = []

        t0 = time.perf_counter()
        frame_idx = 0
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if frame_idx % step == 0:
                    res = self.predict_frame_array(frame, conf_threshold=conf_threshold)
                    tracked_dets: List[DetectionItem] = []
                    for det in res.detections:
                        cx = (det.bounding_box["x1"] + det.bounding_box["x2"]) / 2.0
                        cy = (det.bounding_box["y1"] + det.bounding_box["y2"]) / 2.0
                        matched_id = None
                        for tr in active_tracks:
                            if tr["category"] == det.damage_category and (frame_idx - tr["last_frame"]) <= step * 4:
                                dist = ((cx - tr["cx"]) ** 2 + (cy - tr["cy"]) ** 2) ** 0.5
                                if dist < max(width, height) * 0.12:
                                    matched_id = tr["id"]
                                    tr["cx"], tr["cy"], tr["last_frame"] = cx, cy, frame_idx
                                    break
                        if matched_id is None:
                            matched_id = next_track_id
                            next_track_id += 1
                            active_tracks.append(
                                {
                                    "id": matched_id,
                                    "category": det.damage_category,
                                    "cx": cx,
                                    "cy": cy,
                                    "last_frame": frame_idx,
                                }
                            )
                            det.frame_index = frame_idx
                            det.track_id = matched_id
                            unique_detections.append(det)
                        else:
                            det.frame_index = frame_idx
                            det.track_id = matched_id
                        tracked_dets.append(det)
                    last_frame_dets = tracked_dets

                annotated = draw_detections_on_frame(frame, last_frame_dets)
                writer.write(annotated)

                if progress_cb and frame_idx % max(1, total_frames // 20) == 0:
                    progress_cb(min(99, int((frame_idx / total_frames) * 100)))
                frame_idx += 1
        finally:
            cap.release()
            writer.release()

        if progress_cb:
            progress_cb(100)

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return InferenceResult(
            model_available=True,
            status="COMPLETED",
            detections=unique_detections,
            annotated_path=output_video_path.name,
            inference_latency_ms=latency_ms,
            uncertainty_flagged=any(d.is_uncertain for d in unique_detections),
            message=f"Processed {frame_idx} frames; tracked {len(unique_detections)} unique damage instance(s).",
        )


detector = RoadDamageDetector()
