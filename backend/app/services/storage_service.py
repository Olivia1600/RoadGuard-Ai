from __future__ import annotations

import os
import re
import uuid
from pathlib import Path
from typing import Optional, Tuple
from fastapi import HTTPException, UploadFile, status
from PIL import Image, ExifTags
import imagehash

from app.core.config import settings

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


def sanitize_filename(filename: str) -> str:
    base = Path(filename or "upload").name
    clean = re.sub(r"[^a-zA-Z0-9._-]", "_", base)
    return clean[:100] or "file"


def validate_upload_size(size_bytes: int) -> None:
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if size_bytes > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )


async def save_image_upload(file: UploadFile, subdir: str = "uploads") -> Tuple[str, str]:
    """Validate and save an uploaded image. Returns (relative_path, phash_hex)."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))}",
        )

    content = await file.read()
    validate_upload_size(len(content))

    unique_name = f"{uuid.uuid4().hex}_{sanitize_filename(file.filename or 'image' + ext)}"
    target_dir = settings.storage_root / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / unique_name

    with open(target_path, "wb") as f:
        f.write(content)

    # Validate image integrity & compute perceptual hash
    try:
        with Image.open(target_path) as img:
            img.verify()
        with Image.open(target_path) as img:
            rgb_img = img.convert("RGB")
            phash = str(imagehash.phash(rgb_img))
    except Exception as exc:
        target_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid or corrupted image file: {exc}",
        )

    rel_path = f"{subdir}/{unique_name}"
    return rel_path, phash


async def save_video_upload(file: UploadFile, subdir: str = "uploads") -> str:
    """Validate and save an uploaded video. Returns relative_path."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported video format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_VIDEO_EXTENSIONS))}",
        )

    content = await file.read()
    validate_upload_size(len(content))

    unique_name = f"{uuid.uuid4().hex}_{sanitize_filename(file.filename or 'video' + ext)}"
    target_dir = settings.storage_root / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / unique_name

    with open(target_path, "wb") as f:
        f.write(content)

    return f"{subdir}/{unique_name}"


def extract_exif_gps(image_path: Path) -> Optional[Tuple[float, float]]:
    """Extract GPS (lat, lon) from image EXIF metadata if present."""
    try:
        with Image.open(image_path) as img:
            exif_raw = img._getexif()
            if not exif_raw:
                return None
            exif = {ExifTags.TAGS.get(k, k): v for k, v in exif_raw.items()}
            gps_info = exif.get("GPSInfo")
            if not gps_info:
                return None
            gps_tags = {ExifTags.GPSTAGS.get(k, k): v for k, v in gps_info.items()}

            def _to_deg(vals) -> float:
                d, m, s = [float(x) for x in vals]
                return d + m / 60.0 + s / 3600.0

            lat = _to_deg(gps_tags["GPSLatitude"])
            if gps_tags.get("GPSLatitudeRef") == "S":
                lat = -lat
            lon = _to_deg(gps_tags["GPSLongitude"])
            if gps_tags.get("GPSLongitudeRef") == "W":
                lon = -lon
            return round(lat, 6), round(lon, 6)
    except Exception:
        return None


def resolve_storage_path(rel_path: str) -> Path:
    safe_rel = Path(rel_path)
    full = (settings.storage_root / safe_rel).resolve()
    if not str(full).startswith(str(settings.storage_root.resolve())):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid storage path.")
    return full
