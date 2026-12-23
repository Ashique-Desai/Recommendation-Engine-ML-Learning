"""
config.py - every tunable knob of the API, read from environment variables.

Locally you can put these in backend/.env (see .env.example).
On Render / Hugging Face / etc. set them in the dashboard.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    # --- data & trained models ---
    data_dir: Path = BACKEND_DIR / "data"
    artifacts_dir: Path = BACKEND_DIR / "artifacts"

    # Comma-separated model keys (see app/recommenders/specs.py). The first is the default.
    enabled_models: str = "knn-v1,mf-v1"
    # If a persisted model artifact is missing or stale, train it at startup (slow for MF).
    train_missing_on_startup: bool = True

    # --- recommendation defaults ---
    # Hide movies with fewer ratings than this: too few ratings = noisy predictions.
    min_item_ratings: int = 5

    # --- posters ---
    # Free key from https://www.themoviedb.org/settings/api (v3 key or v4 read token).
    # Unset = no real posters; the UI shows generated ones.
    tmdb_api_key: str | None = None

    # --- database ---
    # SQLite locally; on production set a Postgres URL, e.g. from Neon:
    #   postgresql+psycopg://user:pass@host/db?sslmode=require
    database_url: str = f"sqlite:///{BACKEND_DIR / 'local.db'}"

    # --- CORS: which frontends may call this API ---
    cors_origins: str = "http://localhost:3000"
    # Optional regex, e.g. r"https://.*\.vercel\.app" to allow preview deployments.
    cors_origin_regex: str | None = None

    @property
    def enabled_model_keys(self) -> list[str]:
        return [k.strip() for k in self.enabled_models.split(",") if k.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
