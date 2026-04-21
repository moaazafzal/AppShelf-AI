from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
from playwright.sync_api import Browser, sync_playwright
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import Settings
from app.core.enums import ContactSourceEnum, ContentTypeEnum, StoreEnum


@dataclass
class DiscoveryCandidate:
    app_id: str
    store_url: str
    country: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ScrapedAppData:
    store: StoreEnum
    app_id: str
    package_name: str | None
    app_name: str
    content_type: ContentTypeEnum | None
    genre: str | None
    developer_name: str | None
    store_url: str | None
    icon_url: str | None
    country: str
    last_update_date: date | None
    support_email: str | None
    developer_website: str | None
    developer_phone: str | None
    developer_phone_raw: str | None
    developer_address: str | None
    support_url: str | None
    privacy_url: str | None
    contact_source: ContactSourceEnum
    raw_snapshot_path: str | None


class StoreScraperBase:
    store: StoreEnum

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._playwright = None
        self._browser: Browser | None = None
        self._http = httpx.Client(timeout=20.0, follow_redirects=True)
        self._last_request_at = 0.0

    def __enter__(self):
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=self.settings.playwright_headless)
        return self

    def __exit__(self, exc_type, exc, tb):
        self._http.close()
        if self._browser is not None:
            self._browser.close()
        if self._playwright is not None:
            self._playwright.stop()

    def _throttle(self) -> None:
        min_delay = self.settings.scraper_rate_limit_ms / 1000
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < min_delay:
            time.sleep(min_delay - elapsed)
        self._last_request_at = time.monotonic()

    def _cache_path(self, key: str, suffix: str) -> Path:
        return self.settings.scraper_cache_dir / f"{key}{suffix}"

    def _snapshot_path(self, prefix: str, identifier: str, suffix: str) -> Path:
        slug = hashlib.sha1(identifier.encode("utf-8")).hexdigest()[:12]
        folder = self.settings.raw_snapshot_dir / datetime.now(tz=UTC).strftime("%Y%m%d")
        folder.mkdir(parents=True, exist_ok=True)
        return folder / f"{prefix}_{slug}{suffix}"

    def _read_cached_text(self, key: str, *, suffix: str, max_age_hours: int = 12) -> str | None:
        path = self._cache_path(key, suffix)
        if not path.exists():
            return None
        modified_at = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
        if datetime.now(tz=UTC) - modified_at > timedelta(hours=max_age_hours):
            return None
        return path.read_text(encoding="utf-8")

    def _write_cached_text(self, key: str, value: str, *, suffix: str) -> None:
        path = self._cache_path(key, suffix)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")

    @retry(wait=wait_exponential(multiplier=1, min=1, max=8), stop=stop_after_attempt(3), reraise=True)
    def fetch_json(self, url: str) -> dict[str, Any]:
        key = hashlib.sha1(url.encode("utf-8")).hexdigest()
        cached = self._read_cached_text(key, suffix=".json")
        if cached is not None:
            return json.loads(cached)

        self._throttle()
        response = self._http.get(url, headers={"User-Agent": "AppShelfAI/1.0"})
        response.raise_for_status()
        payload = response.json()
        self._write_cached_text(key, json.dumps(payload), suffix=".json")
        return payload

    @retry(wait=wait_exponential(multiplier=1, min=1, max=8), stop=stop_after_attempt(3), reraise=True)
    def fetch_page_html(self, url: str) -> tuple[str, str]:
        if self._browser is None:
            raise RuntimeError("Browser has not been initialized.")

        key = hashlib.sha1(url.encode("utf-8")).hexdigest()
        cached = self._read_cached_text(key, suffix=".html")
        if cached is not None:
            snapshot = self._snapshot_path(self.store.value, key, ".html")
            snapshot.write_text(cached, encoding="utf-8")
            return cached, str(snapshot)

        self._throttle()
        page = self._browser.new_page()
        try:
            page.goto(url, wait_until="networkidle", timeout=45_000)
            html = page.content()
        finally:
            page.close()

        self._write_cached_text(key, html, suffix=".html")
        snapshot = self._snapshot_path(self.store.value, key, ".html")
        snapshot.write_text(html, encoding="utf-8")
        return html, str(snapshot)

    @retry(wait=wait_exponential(multiplier=1, min=1, max=6), stop=stop_after_attempt(2), reraise=True)
    def fetch_text(self, url: str) -> str:
        self._throttle()
        response = self._http.get(url, headers={"User-Agent": "AppShelfAI/1.0"})
        response.raise_for_status()
        return response.text

    def discover(self, request) -> list[DiscoveryCandidate]:
        raise NotImplementedError

    def scrape(self, candidate: DiscoveryCandidate) -> ScrapedAppData:
        raise NotImplementedError

    def serialize(self, item: ScrapedAppData) -> dict[str, Any]:
        return asdict(item)
