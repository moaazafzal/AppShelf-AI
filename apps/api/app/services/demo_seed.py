from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import ContactSourceEnum, ContentTypeEnum, ScanStatusEnum, StoreEnum
from app.db.models import AppRecord, ScanRecord
from app.services.query_service import compute_stale_days

DEMO_ROWS = [
    {
        "store": StoreEnum.GOOGLE_PLAY,
        "app_id": "com.pocketgames.puzzlearchive",
        "package_name": "com.pocketgames.puzzlearchive",
        "app_name": "Puzzle Archive",
        "content_type": ContentTypeEnum.GAME,
        "genre": "Puzzle",
        "developer_name": "Pocket Games Studio",
        "store_url": "https://play.google.com/store/apps/details?id=com.pocketgames.puzzlearchive",
        "icon_url": "https://images.unsplash.com/photo-1511512578047-dfb367046420?auto=format&fit=crop&w=120&q=80",
        "country": "us",
        "last_update_date": date(2023, 8, 14),
        "support_email": "support@pocketgames.example",
        "developer_website": "https://pocketgames.example",
        "developer_phone": None,
        "developer_address": "New York, USA",
        "support_url": None,
        "privacy_url": None,
        "contact_source": ContactSourceEnum.GOOGLE_PLAY_LISTING,
        "scan_status": ScanStatusEnum.SUCCESS,
    },
    {
        "store": StoreEnum.APP_STORE,
        "app_id": "1234567890",
        "package_name": None,
        "app_name": "Ledgerly Budget",
        "content_type": ContentTypeEnum.APP,
        "genre": "Finance, Productivity",
        "developer_name": "Ledgerly Labs",
        "store_url": "https://apps.apple.com/us/app/ledgerly-budget/id1234567890",
        "icon_url": "https://images.unsplash.com/photo-1556740738-b6a63e27c4df?auto=format&fit=crop&w=120&q=80",
        "country": "us",
        "last_update_date": date(2021, 2, 1),
        "support_email": "hello@ledgerly.example",
        "developer_website": "https://ledgerly.example",
        "developer_phone": "+12025550189",
        "developer_address": None,
        "support_url": "https://ledgerly.example/support",
        "privacy_url": "https://ledgerly.example/privacy",
        "contact_source": ContactSourceEnum.APP_STORE_SUPPORT_PAGE,
        "scan_status": ScanStatusEnum.SUCCESS,
    },
    {
        "store": StoreEnum.GOOGLE_PLAY,
        "app_id": "com.starlight.runner",
        "package_name": "com.starlight.runner",
        "app_name": "Starlight Runner",
        "content_type": ContentTypeEnum.GAME,
        "genre": "Arcade",
        "developer_name": "Nova Circuit",
        "store_url": "https://play.google.com/store/apps/details?id=com.starlight.runner",
        "icon_url": "https://images.unsplash.com/photo-1542751371-adc38448a05e?auto=format&fit=crop&w=120&q=80",
        "country": "gb",
        "last_update_date": date(2022, 3, 9),
        "support_email": "team@novacircuit.example",
        "developer_website": "https://novacircuit.example",
        "developer_phone": "+442079460018",
        "developer_address": "London, United Kingdom",
        "support_url": None,
        "privacy_url": "https://novacircuit.example/privacy",
        "contact_source": ContactSourceEnum.GOOGLE_PLAY_LISTING,
        "scan_status": ScanStatusEnum.SUCCESS,
    },
    {
        "store": StoreEnum.APP_STORE,
        "app_id": "998877665",
        "package_name": None,
        "app_name": "Plantnote Studio",
        "content_type": ContentTypeEnum.APP,
        "genre": "Lifestyle, Productivity",
        "developer_name": "Plantnote Collective",
        "store_url": "https://apps.apple.com/be/app/plantnote-studio/id998877665",
        "icon_url": "https://images.unsplash.com/photo-1466692476868-aef1dfb1e735?auto=format&fit=crop&w=120&q=80",
        "country": "be",
        "last_update_date": date(2024, 6, 4),
        "support_email": "support@plantnote.example",
        "developer_website": "https://plantnote.example",
        "developer_phone": None,
        "developer_address": None,
        "support_url": "https://plantnote.example/help",
        "privacy_url": "https://plantnote.example/privacy",
        "contact_source": ContactSourceEnum.APP_STORE_DEVELOPER_WEBSITE,
        "scan_status": ScanStatusEnum.SUCCESS,
    },
]


def seed_demo_data(db: Session) -> int:
    created_or_updated = 0

    for row in DEMO_ROWS:
        existing = db.scalar(
            select(AppRecord).where(
                AppRecord.store == row["store"],
                AppRecord.app_id == row["app_id"],
                AppRecord.country == row["country"],
            )
        )
        app = existing or AppRecord(**row)
        for key, value in row.items():
            setattr(app, key, value)
        app.stale_days = compute_stale_days(app.last_update_date)
        app.last_scanned_at = datetime.now(tz=UTC)
        db.add(app)
        db.flush()
        db.add(
            ScanRecord(
                app_ref=app.id,
                status=ScanStatusEnum.SUCCESS,
                source_type=f"{app.store.value}_seed",
                raw_snapshot_path=None,
                error_message=None,
            )
        )
        created_or_updated += 1

    db.commit()
    return created_or_updated
