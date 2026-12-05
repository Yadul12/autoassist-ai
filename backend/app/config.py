from functools import lru_cache
import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


def _normalize_db_url(raw: str) -> str:
    url = (raw or "").strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AutoAssist AI"
    app_env: str = "development"
    database_url: str = ""
    postgres_url: str = ""

    jwt_secret_key: str = "autoassist-ai-local-dev-jwt-secret-key-change-in-production-2026"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5178,http://127.0.0.1:5178,http://localhost:4173"
    )

    gemini_api_key: str = ""
    gemini_model: str = "gemini-4-hydrogen"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 10

    @property
    def is_vercel(self) -> bool:
        return bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))

    @property
    def effective_database_url(self) -> str:
        candidate = _normalize_db_url(self.database_url or self.postgres_url)
        if candidate:
            if self.is_vercel and ("127.0.0.1" in candidate or "localhost" in candidate):
                return "sqlite:////tmp/autoassist_ai.db"
            return candidate
        if self.is_vercel:
            return "sqlite:////tmp/autoassist_ai.db"
        return "postgresql+psycopg://autoassist:autoassist_dev_pass@127.0.0.1:5433/autoassist_ai"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_upload_dir(self) -> Path:
        if self.is_vercel:
            p = Path("/tmp/autoassist_uploads")
            p.mkdir(parents=True, exist_ok=True)
            return p
        p = Path(self.upload_dir)
        if not p.is_absolute():
            p = BASE_DIR / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def ai_provider_mode(self) -> str:
        if self.gemini_api_key.strip():
            return "gemini_live"
        if self.openai_api_key.strip():
            return "openai_live"
        return "demo_fallback"


@lru_cache
def get_settings() -> Settings:
    return Settings()
