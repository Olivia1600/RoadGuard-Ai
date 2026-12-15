from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import cv2
import numpy as np
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_password_hash
from app.database.session import Base, SessionLocal, engine
from app.models import (
    DamageCategory,
    DamageDetection,
    MaintenanceStatusHistory,
    MaintenanceTask,
    ModelExperiment,
    ModelVersion,
    Notification,
    RepairRecord,
    RoadReport,
    User,
)


def _generate_demo_road_image(filename: str, kind: str = "pothole") -> str:
    """Create a clean, realistic synthetic road-surface sample image for demonstration."""
    target = settings.storage_root / "uploads" / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return f"uploads/{filename}"

    rng = np.random.default_rng(abs(hash(filename)) % (2**32))
    img = np.full((420, 640, 3), 72, dtype=np.uint8)
    noise = rng.integers(-14, 15, size=img.shape, dtype=np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    # Subtle lane marking
    cv2.line(img, (40, 390), (220, 120), (210, 210, 195), 6)

    if kind == "pothole":
        cv2.ellipse(img, (340, 240), (78, 44), 12, 0, 360, (32, 32, 36), -1)
        cv2.ellipse(img, (340, 240), (82, 48), 12, 0, 360, (98, 95, 92), 3)
    elif kind == "alligator_crack":
        pts = [(220, 180), (280, 220), (350, 200), (410, 260), (310, 300), (240, 260)]
        for i in range(len(pts)):
            cv2.line(img, pts[i], pts[(i + 1) % len(pts)], (25, 25, 25), 2)
        cv2.line(img, pts[0], pts[3], (25, 25, 25), 2)
        cv2.line(img, pts[1], pts[4], (25, 25, 25), 2)
    elif kind == "transverse_crack":
        cv2.line(img, (120, 220), (520, 232), (24, 24, 24), 3)
    elif kind == "longitudinal_crack":
        cv2.line(img, (315, 80), (332, 380), (24, 24, 24), 3)
    elif kind == "repaired":
        cv2.ellipse(img, (340, 240), (84, 50), 12, 0, 360, (54, 54, 58), -1)

    cv2.imwrite(str(target), img)
    return f"uploads/{filename}"


def seed_database(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    citizen = User(
        full_name="Aarav Mehta",
        email="citizen@roadguard.ai",
        phone="+91-9876501001",
        password_hash=get_password_hash("Citizen@123"),
        role="citizen",
    )
    officer = User(
        full_name="Priya Nair (Inspector)",
        email="officer@roadguard.ai",
        phone="+91-9876501002",
        password_hash=get_password_hash("Officer@123"),
        role="officer",
    )
    admin = User(
        full_name="Vikram Rao (Admin)",
        email="admin@roadguard.ai",
        phone="+91-9876501003",
        password_hash=get_password_hash("Admin@123"),
        role="admin",
    )
    db.add_all([citizen, officer, admin])
    db.flush()

    categories = [
        DamageCategory(
            code="pothole",
            name="Pothole (D40)",
            description="Bowl-shaped cavity in the road pavement surface caused by traffic wear and water infiltration.",
            severity_weight=1.35,
            repair_guidance="Clean debris, apply tack coat, fill with hot-mix asphalt, and compact to grade.",
        ),
        DamageCategory(
            code="longitudinal_crack",
            name="Longitudinal Crack (D00)",
            description="Cracks running parallel to the pavement centerline or direction of traffic.",
            severity_weight=0.95,
            repair_guidance="Route and seal with rubberized asphalt crack sealant to prevent moisture ingress.",
        ),
        DamageCategory(
            code="transverse_crack",
            name="Transverse Crack (D10)",
            description="Cracks running perpendicular to the pavement centerline, often due to thermal shrinkage.",
            severity_weight=1.05,
            repair_guidance="Clean with compressed air and apply hot-poured elastomeric sealant.",
        ),
        DamageCategory(
            code="alligator_crack",
            name="Alligator / Fatigue Crack (D20)",
            description="Interconnected polygonal cracks resembling alligator skin, indicating structural base failure.",
            severity_weight=1.25,
            repair_guidance="Full-depth pavement patching and sub-base stabilization required.",
        ),
        DamageCategory(
            code="other_deterioration",
            name="Other Surface Deterioration",
            description="Rutting, raveling, utility cut patches, or edge spalling affecting ride quality.",
            severity_weight=0.85,
            repair_guidance="Inspect surface drainage and schedule localized resurfacing.",
        ),
    ]
    db.add_all(categories)
    db.flush()

    mv1 = ModelVersion(
        model_name="YOLOv8n-RDD2022",
        version="v1.0-baseline",
        dataset_name="RDD2022 (India/Japan/Czech)",
        weights_path=None,
        is_active=True,
        description="Lightweight baseline YOLO architecture configured for 4 primary road damage classes.",
    )
    mv2 = ModelVersion(
        model_name="YOLOv8s-MSFPN-RoadGuard",
        version="v1.1-research",
        dataset_name="RDD2022 + Small-Pothole Aug",
        weights_path=None,
        is_active=False,
        description="Multi-scale feature pyramid configuration targeting small/distant pothole recall.",
    )
    db.add_all([mv1, mv2])
    db.flush()

    now = datetime.now(timezone.utc)
    experiments = [
        ModelExperiment(
            model_version_id=mv1.id,
            configuration={"imgsz": 640, "batch": 16, "epochs": 50, "lr0": 0.01, "augment": "standard"},
            experiment_type="baseline",
            precision=0.712,
            recall=0.648,
            f1_score=0.678,
            map50=0.684,
            map50_95=0.391,
            inference_latency=18.4,
            confusion_matrix=[[142, 12, 8, 5], [14, 118, 11, 7], [9, 13, 129, 9], [6, 4, 10, 156]],
            is_sample_demo=True,
            notes="[Sample Demonstration Benchmark] Baseline YOLOv8n on RDD2022 validation split.",
            experiment_date=now - timedelta(days=14),
        ),
        ModelExperiment(
            model_version_id=mv2.id,
            configuration={"imgsz": 800, "batch": 16, "epochs": 80, "lr0": 0.008, "augment": "mosaic+copy_paste"},
            experiment_type="small_pothole_improvement",
            precision=0.768,
            recall=0.721,
            f1_score=0.744,
            map50=0.742,
            map50_95=0.438,
            inference_latency=29.7,
            confusion_matrix=[[151, 9, 6, 4], [11, 128, 8, 5], [7, 10, 139, 6], [4, 3, 7, 168]],
            is_sample_demo=True,
            notes="[Sample Demonstration Benchmark] Higher resolution + small-object augmentation.",
            experiment_date=now - timedelta(days=7),
        ),
        ModelExperiment(
            model_version_id=mv2.id,
            configuration={"imgsz": 800, "condition": "rain_blur_lowlight_eval"},
            experiment_type="environmental_robustness",
            precision=0.695,
            recall=0.631,
            f1_score=0.661,
            map50=0.659,
            map50_95=0.362,
            inference_latency=30.1,
            confusion_matrix=[[134, 15, 11, 7], [16, 112, 14, 9], [11, 15, 121, 12], [9, 7, 12, 146]],
            is_sample_demo=True,
            notes="[Sample Demonstration Benchmark] Synthetic rain + motion blur robustness evaluation.",
            experiment_date=now - timedelta(days=3),
        ),
    ]
    db.add_all(experiments)

    sample_specs = [
        (
            "Deep Pothole Near Silk Board Junction",
            "[Sample Demo] Large water-logged pothole in outer lane causing traffic slowdown.",
            "Outer Ring Road, Bengaluru",
            12.9177,
            77.6238,
            "pothole",
            "CRITICAL",
            84.5,
            "ASSIGNED",
            "demo_pothole_1.jpg",
            "pothole",
            12,
        ),
        (
            "Alligator Cracking on Indiranagar 100ft Rd",
            "[Sample Demo] Interconnected fatigue cracks near metro pillar 42.",
            "100 Feet Road, Indiranagar",
            12.9784,
            77.6408,
            "alligator_crack",
            "HIGH",
            63.0,
            "IN_PROGRESS",
            "demo_alligator_2.jpg",
            "alligator_crack",
            9,
        ),
        (
            "Transverse Crack Across MG Road",
            "[Sample Demo] Thermal transverse crack spanning two lanes.",
            "MG Road, Bengaluru",
            12.9756,
            77.6066,
            "transverse_crack",
            "MEDIUM",
            41.0,
            "REPORTED",
            "demo_transverse_3.jpg",
            "transverse_crack",
            5,
        ),
        (
            "Longitudinal Seam Crack on Hebbal Flyover",
            "[Sample Demo] Longitudinal crack along asphalt joint.",
            "Hebbal Flyover Approach",
            13.0358,
            77.5970,
            "longitudinal_crack",
            "LOW",
            24.0,
            "VERIFIED",
            "demo_longitudinal_4.jpg",
            "longitudinal_crack",
            20,
        ),
    ]

    repaired_img = _generate_demo_road_image("demo_repaired_after.jpg", "repaired")

    for title, desc, road, lat, lon, cat, sev, score, status_val, img_file, kind, days_ago in sample_specs:
        img_rel = _generate_demo_road_image(img_file, kind)
        r = RoadReport(
            reporter_id=citizen.id,
            title=title,
            description=desc,
            road_name=road,
            latitude=lat,
            longitude=lon,
            image_path=img_rel,
            annotated_image_path=img_rel,
            primary_category=cat,
            severity_estimate=sev,
            severity_score=score,
            damage_status=status_val,
            inference_status="DEMO_SEED",
            inference_metadata={"is_sample_demo": True, "note": "Seeded demonstration record"},
            created_at=now - timedelta(days=days_ago),
        )
        db.add(r)
        db.flush()

        db.add(
            DamageDetection(
                report_id=r.id,
                model_version_id=mv1.id,
                damage_category=cat,
                confidence=0.82,
                bounding_box={"x1": 210, "y1": 160, "x2": 430, "y2": 300, "width": 220, "height": 140},
                severity=sev,
                is_uncertain=False,
            )
        )

        if status_val in {"ASSIGNED", "IN_PROGRESS", "VERIFIED"}:
            task = MaintenanceTask(
                report_id=r.id,
                assigned_team_id="TEAM-ALPHA" if status_val != "VERIFIED" else "TEAM-BRAVO",
                assigned_team_name="BBMP Rapid Patch Unit A" if status_val != "VERIFIED" else "North Zone Resurfacing Crew",
                priority=sev,
                status=status_val,
                work_description=f"Scheduled repair for {cat.replace('_', ' ')} on {road}.",
                assigned_at=now - timedelta(days=days_ago - 1),
                expected_completion=now + timedelta(days=3),
                completed_at=(now - timedelta(days=2)) if status_val == "VERIFIED" else None,
                created_by_id=officer.id,
            )
            db.add(task)
            db.flush()
            db.add(
                MaintenanceStatusHistory(
                    maintenance_task_id=task.id,
                    from_status="REPORTED",
                    to_status=status_val,
                    changed_by_id=officer.id,
                    notes="Seeded demonstration workflow state.",
                )
            )
            if status_val == "VERIFIED":
                db.add(
                    RepairRecord(
                        maintenance_task_id=task.id,
                        before_image_path=img_rel,
                        after_image_path=repaired_img,
                        inspector_id=officer.id,
                        verification_status="VERIFIED",
                        remarks="Surface compacted and sealed; verified on site.",
                    )
                )

    db.add(
        Notification(
            user_id=citizen.id,
            title="Welcome to RoadGuard AI",
            message="Sample demonstration reports have been loaded. Upload a road image in Detect to begin.",
            link="/detect",
        )
    )
    db.commit()


def init_and_seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


if __name__ == "__main__":
    init_and_seed()
    print("Database initialized and seeded successfully.")
