from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    ENABLE_DOCS: bool = True

    # SQLite file. Local default: backend/data/graduation.db.
    # Docker: /data/graduation.db.
    SQLITE_PATH: str = str(BASE_DIR / "data" / "graduation.db")

    JWT_SECRET: str = "dev-only-change-me-please-32-bytes-minimum"
    JWT_EXPIRE_MINUTES: int = 720
    COOKIE_NAME: str = "gc_session"
    COOKIE_SECURE: bool = False

    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "Admin@12345"
    STAFF_PASSWORD: str = "Staff@12345"
    SEED_ON_START: bool = False
    SEED_DEMO_STATE: bool = True

    STATIC_DIR: str = str(BASE_DIR / "static")
    ALLOWED_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:8000,http://127.0.0.1:8000"
    )
    RATE_LIMIT_ENABLED: bool = True

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()