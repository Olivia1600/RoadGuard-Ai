from __future__ import annotations

from typing import Dict, Tuple

CATEGORY_WEIGHTS: Dict[str, float] = {
    "pothole": 1.35,
    "alligator_crack": 1.25,
    "transverse_crack": 1.05,
    "longitudinal_crack": 0.95,
    "other_deterioration": 0.85,
}


def estimate_visual_severity(
    damage_category: str,
    bbox_area_ratio: float,
    confidence: float,
) -> Tuple[str, float, str]:
    """
    Transparent, explainable visual severity estimation.
    Note: A single RGB image cannot measure physical pothole depth or true dimensions.
    Returns (severity_label, score_0_to_100, explanation).
    """
    cat_key = damage_category.lower().replace(" ", "_")
    weight = CATEGORY_WEIGHTS.get(cat_key, 1.0)

    # Area ratio typically ranges 0.005 (tiny) to 0.25+ (very large in frame)
    area_score = min(1.0, bbox_area_ratio / 0.15) * 60.0
    category_score = min(30.0, (weight / 1.35) * 30.0)
    conf_score = max(0.0, min(1.0, confidence)) * 10.0

    total = round(min(100.0, area_score + category_score + conf_score), 2)

    if total >= 72.0:
        label = "CRITICAL"
    elif total >= 50.0:
        label = "HIGH"
    elif total >= 28.0:
        label = "MEDIUM"
    else:
        label = "LOW"

    explanation = (
        f"Visual severity estimate ({label}, score {total}/100) based on relative bounding-box "
        f"area ({bbox_area_ratio:.1%}), category weight ({weight:.2f}), and model confidence ({confidence:.2f}). "
        f"Physical depth is not measured from single RGB imagery."
    )
    return label, total, explanation
