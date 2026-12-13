from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "CampusIQ"
    APP_ENV: str = "development"
    DEBUG: bool = False

    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/campusiq"

    JWT_SECRET_KEY: str = "dev-fallback-secret-change-in-env"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    UPLOAD_DIR: str = "backend/storage/uploads"
    MAX_UPLOAD_MB: int = 5

    MODELS_DIR: str = "models"
    DATASETS_DIR: str = "datasets"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_root(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def models_root(self) -> Path:
        p = Path(self.MODELS_DIR)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        return p

    @property
    def datasets_root(self) -> Path:
        p = Path(self.DATASETS_DIR)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
