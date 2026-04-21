from __future__ import annotations

from enum import StrEnum


class StoreEnum(StrEnum):
    GOOGLE_PLAY = "google_play"
    APP_STORE = "app_store"


class ContentTypeEnum(StrEnum):
    APP = "app"
    GAME = "game"


class ContactSourceEnum(StrEnum):
    GOOGLE_PLAY_LISTING = "Google Play listing"
    APP_STORE_SUPPORT_PAGE = "App Store linked support page"
    APP_STORE_DEVELOPER_WEBSITE = "App Store linked developer website"
    NOT_FOUND = "Not found"


class ScanStatusEnum(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL = "partial"
    ERROR = "error"


class ComparisonModeEnum(StrEnum):
    BEFORE = "before"
    AFTER = "after"
    ON = "on"
    BETWEEN = "between"


class StoreFilterEnum(StrEnum):
    GOOGLE_PLAY = "google_play"
    APP_STORE = "app_store"
    BOTH = "both"


class ContentTypeFilterEnum(StrEnum):
    APPS = "apps"
    GAMES = "games"
    BOTH = "both"


class SortByEnum(StrEnum):
    OLDEST_UPDATE = "oldest_update"
    NEWEST_UPDATE = "newest_update"
    APP_NAME = "app_name"
    DEVELOPER_NAME = "developer_name"
    STALE_DAYS = "stale_days"
