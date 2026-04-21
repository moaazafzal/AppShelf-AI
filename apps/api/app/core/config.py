from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    port: int = 8000
    database_url: str = "postgresql+psycopg://appshelf:appshelf@localhost:5432/appshelf"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000"
    scraper_cache_dir: Path = Path("scraper_cache")
    raw_snapshot_dir: Path = Path("raw_snapshots")
    scan_default_limit: int = 25
    scraper_rate_limit_ms: int = 1200
    playwright_headless: bool = True

    @computed_field
    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.scraper_cache_dir.mkdir(parents=True, exist_ok=True)
    settings.raw_snapshot_dir.mkdir(parents=True, exist_ok=True)
    return settings

