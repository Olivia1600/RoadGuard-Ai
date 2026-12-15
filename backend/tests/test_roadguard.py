from __future__ import annotations

import io
from PIL import Image
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _make_png_bytes(color=(90, 90, 95)) -> bytes:
    img = Image.new("RGB", (320, 240), color=color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health_and_public_stats(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    stats = client.get("/api/dashboard/public-stats")
    assert stats.status_code == 200
    assert "total_reports" in stats.json()


def test_end_to_end_citizen_to_officer_workflow(client: TestClient):
    # 1. Register citizen (attempting admin role must still yield citizen)
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Citizen",
            "email": "e2e_citizen@roadguard.ai",
            "phone": "+91-9999900001",
            "password": "Password@123",
            "role": "admin",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["user"]["role"] == "citizen"
    citizen_token = reg.json()["access_token"]
    c_headers = {"Authorization": f"Bearer {citizen_token}"}

    # 2. Invalid upload rejected
    bad_up = client.post(
        "/api/detection/image",
        headers=c_headers,
        files={"file": ("bad.txt", b"not-an-image", "text/plain")},
    )
    assert bad_up.status_code == 400

    # 3. Valid image detection (model unconfigured -> honest status, no fabricated boxes)
    img_bytes = _make_png_bytes()
    det = client.post(
        "/api/detection/image",
        headers=c_headers,
        files={"file": ("road.png", img_bytes, "image/png")},
        data={"conf_threshold": "0.25", "title": "E2E Detection"},
    )
    assert det.status_code == 200
    det_data = det.json()
    assert det_data["model_available"] is False
    assert det_data["status"] == "MODEL_UNCONFIGURED"
    assert det_data["detections"] == []

    # 4. Submit road report with GPS
    rep1 = client.post(
        "/api/reports",
        headers=c_headers,
        files={"image": ("pothole1.png", img_bytes, "image/png")},
        data={
            "title": "E2E Pothole Report",
            "road_name": "Test Ring Road",
            "latitude": "12.9716",
            "longitude": "77.5946",
            "primary_category": "pothole",
        },
    )
    assert rep1.status_code == 201
    report_id = rep1.json()["id"]

    # 5. Submit nearby duplicate report -> duplicate candidate created
    rep2 = client.post(
        "/api/reports",
        headers=c_headers,
        files={"image": ("pothole2.png", img_bytes, "image/png")},
        data={
            "title": "E2E Nearby Duplicate",
            "road_name": "Test Ring Road",
            "latitude": "12.9717",
            "longitude": "77.5947",
            "primary_category": "pothole",
        },
    )
    assert rep2.status_code == 201
    assert rep2.json()["potential_duplicates_count"] >= 1

    # 6. Map endpoint includes the report
    m = client.get("/api/map/reports", headers=c_headers)
    assert m.status_code == 200
    assert any(item["id"] == report_id for item in m.json())

    # 7. Citizen cannot create maintenance task (RBAC)
    forbidden = client.post(
        "/api/maintenance",
        headers=c_headers,
        json={"report_id": report_id, "priority": "HIGH"},
    )
    assert forbidden.status_code == 403

    # 8. Log in as seeded officer
    off_login = client.post(
        "/api/auth/login",
        json={"email": "officer@roadguard.ai", "password": "Officer@123"},
    )
    assert off_login.status_code == 200
    o_headers = {"Authorization": f"Bearer {off_login.json()['access_token']}"}

    # 9. Officer overrides severity & creates maintenance task
    upd = client.put(
        f"/api/reports/{report_id}",
        headers=o_headers,
        json={"severity_estimate": "CRITICAL", "damage_status": "INSPECTED"},
    )
    assert upd.status_code == 200
    assert upd.json()["severity_estimate"] == "CRITICAL"

    task_res = client.post(
        "/api/maintenance",
        headers=o_headers,
        json={
            "report_id": report_id,
            "assigned_team_id": "TEAM-E2E",
            "assigned_team_name": "E2E Rapid Crew",
            "priority": "CRITICAL",
            "work_description": "Patch pothole immediately",
        },
    )
    assert task_res.status_code == 201
    task_id = task_res.json()["id"]

    # 10. Upload repair evidence & verify
    after_bytes = _make_png_bytes(color=(60, 60, 62))
    ev_res = client.post(
        f"/api/maintenance/{task_id}/repair-evidence",
        headers=o_headers,
        files={"after_image": ("repaired.png", after_bytes, "image/png")},
        data={"remarks": "Filled and compacted"},
    )
    assert ev_res.status_code == 200

    ver_res = client.post(
        f"/api/maintenance/{task_id}/verify",
        headers=o_headers,
        json={"verification_status": "VERIFIED", "remarks": "Verified clean surface"},
    )
    assert ver_res.status_code == 200
    assert ver_res.json()["status"] == "VERIFIED"

    # 11. Research metrics & CSV export
    res_metrics = client.get("/api/research/metrics", headers=o_headers)
    assert res_metrics.status_code == 200
    assert res_metrics.json()["total_experiments"] >= 1

    csv_res = client.get("/api/reports/export/csv", headers=o_headers)
    assert csv_res.status_code == 200
    assert "E2E Pothole Report" in csv_res.text
