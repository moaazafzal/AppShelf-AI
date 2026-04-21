from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import (
    ComparisonModeEnum,
    ContactSourceEnum,
    ContentTypeEnum,
    ContentTypeFilterEnum,
    ScanStatusEnum,
    SortByEnum,
    StoreEnum,
    StoreFilterEnum,
)


class ScanRequest(BaseModel):
    store: StoreFilterEnum = StoreFilterEnum.BOTH
    content_type: ContentTypeFilterEnum = ContentTypeFilterEnum.GAMES
    search_term: str | None = None
    category: str | None = None
    country: str = Field(default="us", min_length=2, max_length=8)
    limit: int = Field(default=25, ge=1, le=100)


class ScanQueueResponse(BaseModel):
    task_id: str
    status: str
    message: str


class DemoSeedResponse(BaseModel):
    created_or_updated: int
    message: str


class ScanResultRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: ScanStatusEnum
    source_type: str
    scanned_at: datetime
    error_message: str | None = None
    raw_snapshot_path: str | None = None


class AppResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    app_name: str
    store: StoreEnum
    content_type: ContentTypeEnum | None = None
    genre: str | None = None
    developer_name: str | None = None
    last_update_date: date | None = None
    stale_days: int | None = None
    support_email: str | None = None
    developer_website: str | None = None
    developer_phone: str | None = None
    developer_phone_display: str
    developer_address: str | None = None
    store_url: str | None = None
    icon_url: str | None = None
    country: str | None = None
    support_url: str | None = None
    privacy_url: str | None = None
    contact_source: ContactSourceEnum
    scan_status: ScanStatusEnum
    last_scanned_at: datetime | None = None


class AppDetailsResponse(AppResult):
    scans: list[ScanResultRecord]


class PaginatedResults(BaseModel):
    items: list[AppResult]
    total: int
    page: int
    page_size: int


class FilterOptionsResponse(BaseModel):
    developers: list[str]
    genres: list[str]
    countries: list[str]
    years: list[int]


class ResultsQuery(BaseModel):
    store: StoreFilterEnum = StoreFilterEnum.BOTH
    content_type: ContentTypeFilterEnum = ContentTypeFilterEnum.GAMES
    developer_name: str | None = None
    app_name: str | None = None
    genre: str | None = None
    country: str | None = None
    comparison_mode: ComparisonModeEnum = ComparisonModeEnum.BEFORE
    year: int | None = None
    month: int | None = None
    day: int | None = None
    exact_date: date | None = None
    start_date: date | None = None
    end_date: date | None = None
    sort_by: SortByEnum = SortByEnum.OLDEST_UPDATE
    sort_order: str = "asc"
    page: int = 1
    page_size: int = 25
