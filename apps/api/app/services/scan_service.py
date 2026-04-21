from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.enums import ScanStatusEnum, StoreEnum
from app.db.models import AppRecord, ScanRecord
from app.db.session import SessionLocal
from app.schemas.api import ScanRequest
from app.services.query_service import compute_stale_days
from app.services.scrapers.apple_app_store import AppleAppStoreScraper
from app.services.scrapers.base import DiscoveryCandidate, ScrapedAppData
from app.services.scrapers.google_play import GooglePlayScraper

settings = get_settings()


def queueable_stores(store_filter: str) -> list[StoreEnum]:
    if store_filter == "both":
        return [StoreEnum.GOOGLE_PLAY, StoreEnum.APP_STORE]
    return [StoreEnum(store_filter)]


def upsert_app_record(db: Session, scraped: ScrapedAppData, status: ScanStatusEnum) -> AppRecord:
    existing = db.scalar(
        select(AppRecord).where(
            AppRecord.store == scraped.store,
            AppRecord.app_id == scraped.app_id,
            AppRecord.country == scraped.country.lower(),
        )
    )
    app = existing or AppRecord(
        store=scraped.store,
        app_id=scraped.app_id,
        country=scraped.country.lower(),
        package_name=scraped.package_name,
        app_name=scraped.app_name,
    )

    app.package_name = scraped.package_name
    app.app_name = scraped.app_name
    app.content_type = scraped.content_type
    app.genre = scraped.genre
    app.developer_name = scraped.developer_name
    app.store_url = scraped.store_url
    app.icon_url = scraped.icon_url
    app.country = scraped.country.lower()
    app.last_update_date = scraped.last_update_date
    app.stale_days = compute_stale_days(scraped.last_update_date)
    app.support_email = scraped.support_email
    app.developer_website = scraped.developer_website
    app.developer_phone = scraped.developer_phone
    app.developer_phone_raw = scraped.developer_phone_raw
    app.developer_address = scraped.developer_address
    app.support_url = scraped.support_url
    app.privacy_url = scraped.privacy_url
    app.contact_source = scraped.contact_source
    app.scan_status = status
    app.last_scanned_at = datetime.now(tz=UTC)
    db.add(app)
    db.flush()
    return app


def record_scan(
    db: Session,
    *,
    app: AppRecord | None,
    status: ScanStatusEnum,
    source_type: str,
    raw_snapshot_path: str | None = None,
    error_message: str | None = None,
) -> None:
    db.add(
        ScanRecord(
            app_ref=app.id if app else None,
            status=status,
            source_type=source_type,
            raw_snapshot_path=raw_snapshot_path,
            error_message=error_message,
        )
    )


def _scraper_for(store: StoreEnum):
    if store == StoreEnum.GOOGLE_PLAY:
        return GooglePlayScraper
    return AppleAppStoreScraper


def run_scan_job(payload: dict) -> dict[str, int]:
    request = ScanRequest.model_validate(payload)
    created_or_updated = 0

    with SessionLocal() as db:
        for store in queueable_stores(request.store):
            scraper_cls = _scraper_for(store)
            with scraper_cls(settings) as scraper:
                candidates = scraper.discover(request)
                for candidate in candidates:
                    try:
                        scraped = scraper.scrape(candidate)
                        app = upsert_app_record(db, scraped, ScanStatusEnum.SUCCESS)
                        record_scan(
                            db,
                            app=app,
                            status=ScanStatusEnum.SUCCESS,
                            source_type=f"{store.value}_scan",
                            raw_snapshot_path=scraped.raw_snapshot_path,
                        )
                        created_or_updated += 1
                    except Exception as exc:
                        record_scan(
                            db,
                            app=None,
                            status=ScanStatusEnum.ERROR,
                            source_type=f"{store.value}_scan",
                            error_message=str(exc),
                        )
                db.commit()
    return {"processed": created_or_updated}


def run_rescan_job(app_id: int) -> dict[str, int]:
    with SessionLocal() as db:
        app = db.get(AppRecord, app_id)
        if app is None:
            raise ValueError(f"App with id {app_id} was not found.")

        candidate = DiscoveryCandidate(
            app_id=app.app_id,
            store_url=app.store_url or "",
            country=app.country,
            metadata={},
        )

        scraper_cls = _scraper_for(app.store)
        with scraper_cls(settings) as scraper:
            try:
                scraped = scraper.scrape(candidate)
                refreshed = upsert_app_record(db, scraped, ScanStatusEnum.SUCCESS)
                record_scan(
                    db,
                    app=refreshed,
                    status=ScanStatusEnum.SUCCESS,
                    source_type=f"{app.store.value}_rescan",
                    raw_snapshot_path=scraped.raw_snapshot_path,
                )
            except Exception as exc:
                app.scan_status = ScanStatusEnum.ERROR
                record_scan(
                    db,
                    app=app,
                    status=ScanStatusEnum.ERROR,
                    source_type=f"{app.store.value}_rescan",
                    error_message=str(exc),
                )
            db.commit()

    return {"rescanned": 1}

