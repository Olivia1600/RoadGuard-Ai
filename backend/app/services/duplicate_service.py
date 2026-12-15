from __future__ import annotations

import math
from typing import List, Optional
from sqlalchemy.orm import Session
import imagehash

from app.models import DuplicateReport, RoadReport


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def phash_similarity(hash1: Optional[str], hash2: Optional[str]) -> float:
    if not hash1 or not hash2:
        return 0.0
    try:
        h1 = imagehash.hex_to_hash(hash1)
        h2 = imagehash.hex_to_hash(hash2)
        dist = h1 - h2
        # 64-bit hash: distance 0 -> 1.0 similarity, >= 32 -> 0.0
        return max(0.0, 1.0 - (dist / 32.0))
    except Exception:
        return 0.0


def find_potential_duplicates(
    db: Session,
    report: RoadReport,
    radius_meters: float = 150.0,
) -> List[DuplicateReport]:
    """
    Search existing reports within radius_meters and compute duplicate likelihood score
    using GPS proximity, perceptual image hash, and damage category.
    Never auto-merges; creates PENDING DuplicateReport candidates for human review.
    """
    if report.latitude is None or report.longitude is None:
        return []

    candidates = (
        db.query(RoadReport)
        .filter(
            RoadReport.id != report.id,
            RoadReport.latitude.isnot(None),
            RoadReport.longitude.isnot(None),
            RoadReport.damage_status != "MERGED_DUPLICATE",
        )
        .all()
    )

    created: List[DuplicateReport] = []
    for other in candidates:
        dist = haversine_meters(report.latitude, report.longitude, other.latitude, other.longitude)
        if dist > radius_meters:
            continue

        geo_score = max(0.0, 1.0 - (dist / radius_meters))
        img_score = phash_similarity(report.image_phash, other.image_phash)
        cat_score = (
            1.0
            if (report.primary_category and other.primary_category and report.primary_category == other.primary_category)
            else 0.3
        )
        similarity = round(0.50 * geo_score + 0.35 * img_score + 0.15 * cat_score, 3)

        if similarity >= 0.45:
            existing = (
                db.query(DuplicateReport)
                .filter(
                    DuplicateReport.primary_report_id == other.id,
                    DuplicateReport.duplicate_report_id == report.id,
                )
                .first()
            )
            if not existing:
                dup = DuplicateReport(
                    primary_report_id=other.id,
                    duplicate_report_id=report.id,
                    similarity_score=similarity,
                    distance_meters=round(dist, 2),
                    review_status="PENDING",
                )
                db.add(dup)
                created.append(dup)

    if created:
        db.commit()
        for item in created:
            db.refresh(item)
    return created
