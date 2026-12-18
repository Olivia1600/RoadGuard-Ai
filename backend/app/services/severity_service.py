from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import cv2
import numpy as np

CATEGORY_WEIGHTS: Dict[str, float] = {
    "pothole": 1.35,
    "alligator_crack": 1.25,
    "transverse_crack": 1.05,
    "longitudinal_crack": 0.95,
    "other_deterioration": 0.85,
}


def compute_region_visual_metrics(
    img_bgr: Optional[np.ndarray],
    x1: float,
    y1: float,
    x2: float,
    y2: float,
) -> Dict[str, float]:
    """
    Compute image-based surface metrics inside the detected bounding box:
    - darkness_contrast: how much darker/shadowed the defect interior is vs surrounding road
    - edge_roughness: Laplacian variance / texture roughness inside the defect
    """
    if img_bgr is None or img_bgr.size == 0:
        return {"darkness_contrast": 0.0, "edge_roughness": 0.0}

    h, w = img_bgr.shape[:2]
    ix1, iy1 = max(0, int(x1)), max(0, int(y1))
    ix2, iy2 = min(w, int(x2)), min(h, int(y2))
    if ix2 <= ix1 + 2 or iy2 <= iy1 + 2:
        return {"darkness_contrast": 0.0, "edge_roughness": 0.0}

    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    roi = gray[iy1:iy2, ix1:ix2]

    # Surrounding ring for local pavement baseline
    pad_x = max(8, int((ix2 - ix1) * 0.25))
    pad_y = max(8, int((iy2 - iy1) * 0.25))
    ox1, oy1 = max(0, ix1 - pad_x), max(0, iy1 - pad_y)
    ox2, oy2 = min(w, ix2 + pad_x), min(h, iy2 + pad_y)
    outer = gray[oy1:oy2, ox1:ox2]

    roi_mean = float(np.mean(roi))
    outer_mean = float(np.mean(outer)) if outer.size > 0 else roi_mean
    darkness_contrast = max(0.0, min(1.0, (outer_mean - roi_mean + 15.0) / 65.0))

    lap_var = float(cv2.Laplacian(roi, cv2.CV_64F).var())
    edge_roughness = max(0.0, min(1.0, lap_var / 600.0))

    return {
        "darkness_contrast": round(darkness_contrast, 3),
        "edge_roughness": round(edge_roughness, 3),
    }


def estimate_visual_severity(
    damage_category: str,
    bbox_area_ratio: float,
    confidence: float,
    darkness_contrast: float = 0.0,
    edge_roughness: float = 0.0,
) -> Tuple[str, float, str, Dict[str, Any]]:
    """
    Multi-metric visual severity estimation matrix.
    Combines:
      1. Relative bounding-box area (0–45 pts)
      2. Category structural weight (0–25 pts)
      3. Interior darkness/shadow contrast (0–12 pts)
      4. Surface edge roughness / spalling texture (0–10 pts)
      5. Model confidence (0–8 pts)
    Note: A single RGB image cannot measure physical pothole depth.
    """
    cat_key = damage_category.lower().replace(" ", "_")
    weight = CATEGORY_WEIGHTS.get(cat_key, 1.0)

    area_pts = min(1.0, bbox_area_ratio / 0.12) * 45.0
    category_pts = min(25.0, (weight / 1.35) * 25.0)
    contrast_pts = max(0.0, min(1.0, darkness_contrast)) * 12.0
    roughness_pts = max(0.0, min(1.0, edge_roughness)) * 10.0
    conf_pts = max(0.0, min(1.0, confidence)) * 8.0

    total = round(min(100.0, area_pts + category_pts + contrast_pts + roughness_pts + conf_pts), 2)

    if total >= 70.0:
        label = "CRITICAL"
    elif total >= 52.0:
        label = "HIGH"
    elif total >= 34.0:
        label = "MEDIUM"
    else:
        label = "LOW"

    metrics_matrix = {
        "area_ratio_pct": round(bbox_area_ratio * 100.0, 2),
        "category_weight": weight,
        "darkness_contrast": round(darkness_contrast, 3),
        "edge_roughness": round(edge_roughness, 3),
        "confidence": round(confidence, 4),
        "area_points": round(area_pts, 1),
        "category_points": round(category_pts, 1),
        "contrast_points": round(contrast_pts, 1),
        "roughness_points": round(roughness_pts, 1),
        "confidence_points": round(conf_pts, 1),
        "composite_score": total,
    }

    explanation = (
        f"Visual severity estimate ({label}, score {total}/100) from area ({bbox_area_ratio:.1%}), "
        f"contrast ({darkness_contrast:.2f}), roughness ({edge_roughness:.2f}), "
        f"category weight ({weight:.2f}x), and confidence ({confidence:.2f})."
    )
    return label, total, explanation, metrics_matrix


def build_detection_matrix_summary(detections: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate all detected defects into a severity count & metrics matrix."""
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    total_area_pct = 0.0
    conf_sum = 0.0
    for d in detections:
        sev = d.get("severity", "LOW")
        if sev in counts:
            counts[sev] += 1
        m = d.get("severity_metrics") or {}
        total_area_pct += float(m.get("area_ratio_pct", 0.0))
        conf_sum += float(d.get("confidence", 0.0))

    n = len(detections)
    return {
        "total_detected": n,
        "severity_counts": counts,
        "total_damaged_area_pct": round(total_area_pct, 2),
        "avg_confidence": round(conf_sum / n, 4) if n > 0 else 0.0,
    }
