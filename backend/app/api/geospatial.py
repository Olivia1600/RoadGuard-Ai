from __future__ import annotations

from typing import Optional
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models import RoadReport, User
from app.services.duplicate_service import haversine_meters

router = APIRouter(prefix="/api/map", tags=["Geospatial & GIS"])


class ReverseGeocodeRequest(BaseModel):
    latitude: float
    longitude: float


@router.get("/reports")
def map_reports(
    category: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(RoadReport).filter(
        RoadReport.latitude.isnot(None),
        RoadReport.longitude.isnot(None),
        RoadReport.damage_status != "MERGED_DUPLICATE",
    )
    if category:
        q = q.filter(RoadReport.primary_category == category)
    if severity:
        q = q.filter(RoadReport.severity_estimate == severity)
    if status:
        q = q.filter(RoadReport.damage_status == status)

    reports = q.order_by(RoadReport.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "road_name": r.road_name,
            "latitude": r.latitude,
            "longitude": r.longitude,
            "primary_category": r.primary_category,
            "severity_estimate": r.severity_estimate,
            "damage_status": r.damage_status,
            "created_at": r.created_at.isoformat(),
        }
        for r in reports
    ]


@router.get("/nearby")
def nearby_reports(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_meters: float = Query(1000.0, ge=50, le=50000),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    reports = (
        db.query(RoadReport)
        .filter(
            RoadReport.latitude.isnot(None),
            RoadReport.longitude.isnot(None),
            RoadReport.damage_status != "MERGED_DUPLICATE",
        )
        .all()
    )
    results = []
    for r in reports:
        dist = haversine_meters(latitude, longitude, r.latitude, r.longitude)
        if dist <= radius_meters:
            results.append(
                {
                    "id": r.id,
                    "title": r.title,
                    "road_name": r.road_name,
                    "latitude": r.latitude,
                    "longitude": r.longitude,
                    "primary_category": r.primary_category,
                    "severity_estimate": r.severity_estimate,
                    "damage_status": r.damage_status,
                    "distance_meters": round(dist, 1),
                }
            )
    results.sort(key=lambda x: x["distance_meters"])
    return results


@router.get("/heatmap")
def map_heatmap(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    sev_weight = {"LOW": 0.25, "MEDIUM": 0.5, "HIGH": 0.8, "CRITICAL": 1.0}
    reports = (
        db.query(RoadReport)
        .filter(RoadReport.latitude.isnot(None), RoadReport.longitude.isnot(None))
        .all()
    )
    return [
        {
            "latitude": r.latitude,
            "longitude": r.longitude,
            "intensity": sev_weight.get(r.severity_estimate, 0.4),
        }
        for r in reports
    ]


@router.post("/reverse-geocode")
async def reverse_geocode(
    payload: ReverseGeocodeRequest,
    _: User = Depends(get_current_user),
):
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {
        "format": "jsonv2",
        "lat": payload.latitude,
        "lon": payload.longitude,
    }
    headers = {"User-Agent": settings.GEOCODING_USER_AGENT}
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url, params=params, headers=headers)
            if resp.status_code != 200:
                return {"display_name": None, "road": None, "provider": settings.GEOCODING_PROVIDER}
            data = resp.json()
            addr = data.get("address", {})
            return {
                "display_name": data.get("display_name"),
                "road": addr.get("road") or addr.get("highway") or addr.get("suburb"),
                "city": addr.get("city") or addr.get("town") or addr.get("county"),
                "provider": settings.GEOCODING_PROVIDER,
            }
    except Exception:
        return {"display_name": None, "road": None, "provider": settings.GEOCODING_PROVIDER}
