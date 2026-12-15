from __future__ import annotations

import time
from collections import defaultdict
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.api import auth, dashboard, detection, duplicates, geospatial, maintenance, notifications, reports, research
from app.core.config import settings
from app.database.seed import init_and_seed
from app.services.storage_service import resolve_storage_path

# Simple in-memory sliding-window rate limiter for auth endpoints
_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_and_seed()
    yield


app = FastAPI(
    title="RoadGuard AI API",
    description="Intelligent Computer Vision-Based Road Damage Detection, Severity Assessment and Geospatial Maintenance Management System",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def auth_rate_limit_middleware(request: Request, call_next):
    if request.url.path in {"/api/auth/login", "/api/auth/register", "/api/auth/forgot-password"}:
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        bucket = [t for t in _RATE_BUCKETS[client_ip] if now - t < 60.0]
        if len(bucket) >= 30:
            return JSONResponse(status_code=429, content={"detail": "Too many requests. Please try again shortly."})
        bucket.append(now)
        _RATE_BUCKETS[client_ip] = bucket
    return await call_next(request)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "database_backend": "postgresql" if settings.is_postgres else "sqlite",
    }


@app.get("/api/storage/file/{subdir}/{filename}")
def serve_storage_file(subdir: str, filename: str):
    if subdir not in {"uploads", "processed", "reports"}:
        raise HTTPException(status_code=403, detail="Access denied.")
    path = resolve_storage_path(f"{subdir}/{filename}")
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="File not found.")
    return FileResponse(path)


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(detection.router)
app.include_router(reports.router)
app.include_router(geospatial.router)
app.include_router(duplicates.router)
app.include_router(maintenance.router)
app.include_router(research.router)
app.include_router(notifications.router)
