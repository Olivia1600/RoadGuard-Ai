from __future__ import annotations

import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "RoadGuard AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "roadguard-dev-secret-key-change-in-production-64chars-minimum"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'roadguard_dev.db').as_posix()}"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    STORAGE_BACKEND: str = "local"
    STORAGE_LOCAL_DIR: str = str(ROOT_DIR / "storage")
    MAX_UPLOAD_SIZE_MB: int = 100

    AI_MODEL_WEIGHTS_PATH: str = ""
    AI_CONFIDENCE_THRESHOLD: float = 0.25
    AI_IOU_THRESHOLD: float = 0.45
    AI_DEVICE: str = "cpu"

    GEOCODING_PROVIDER: str = "nominatim"
    GEOCODING_USER_AGENT: str = "RoadGuardAI/1.0"

    SMTP_ENABLED: bool = False
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@roadguard.ai"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def storage_root(self) -> Path:
        p = Path(self.STORAGE_LOCAL_DIR)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        for sub in ("uploads", "processed", "reports"):
            (p / sub).mkdir(parents=True, exist_ok=True)
        return p

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql")


settings = Settings()
