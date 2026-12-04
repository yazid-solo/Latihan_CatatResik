from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Konfigurasi server-only Backend CatatResik (.env)."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    APP_NAME: str = "CatatResik API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "production"

    # Supabase (JANGAN pernah gunakan service_role key untuk query user!)
    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""

    # Google Gemini API (server-only)
    GEMINI_API_KEY: str = ""
    GEMINI_API_KEY_FALLBACK: str = ""
    GEMINI_MODEL: str = "gemini-4-hydrogen"
    GEMINI_FALLBACK_MODEL: str = "gemini-3.5-flash-lite"

    # CORS ketat (pisahkan beberapa origin dengan koma)
    ALLOWED_ORIGINS: str = "http://localhost:3000,https://catatresik.vercel.app"

    # Batas keamanan upload & rate limit endpoint AI
    MAX_UPLOAD_BYTES: int = Field(default=4 * 1024 * 1024, ge=1024)
    AI_RATE_LIMIT_REQUESTS: int = Field(default=20, ge=1)
    AI_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1)

    @property
    def allowed_origins_list(self) -> list[str]:
        origins: list[str] = []
        for raw in self.ALLOWED_ORIGINS.split(","):
            cleaned = raw.strip().rstrip("/")
            if cleaned and cleaned != "*":
                origins.append(cleaned)
        return origins

    @property
    def gemini_api_keys(self) -> list[str]:
        keys: list[str] = []
        for candidate in (self.GEMINI_API_KEY, self.GEMINI_API_KEY_FALLBACK):
            cleaned = candidate.strip()
            if cleaned and not cleaned.startswith("<"):
                keys.append(cleaned)
        return keys

    @property
    def is_supabase_configured(self) -> bool:
        url = self.SUPABASE_URL.strip()
        key = self.SUPABASE_PUBLISHABLE_KEY.strip()
        return bool(url) and bool(key) and "<" not in url and not key.endswith("...")

    @property
    def is_gemini_configured(self) -> bool:
        return len(self.gemini_api_keys) > 0


@lru_cache
def get_settings() -> Settings:
    return Settings()
