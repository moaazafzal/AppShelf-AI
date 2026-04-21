from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.enums import ContentTypeEnum, SortByEnum, StoreEnum
from app.db.models import AppRecord
from app.schemas.api import AppDetailsResponse, AppResult, FilterOptionsResponse, ResultsQuery
from app.services.date_filters import build_date_clause


def normalize_content_type_filter(value: str):
    if value == "apps":
        return ContentTypeEnum.APP
    if value == "games":
        return ContentTypeEnum.GAME
    return None


def compute_stale_days(last_update_date: date | None) -> int | None:
    if last_update_date is None:
        return None
    return max((datetime.now(tz=UTC).date() - last_update_date).days, 0)


def build_results_query(filters: ResultsQuery) -> Select[tuple[AppRecord]]:
    stmt = select(AppRecord)

    if filters.store in ("google_play", "app_store"):
        stmt = stmt.where(AppRecord.store == StoreEnum(filters.store))

    normalized_type = normalize_content_type_filter(filters.content_type)
    if normalized_type is not None:
        stmt = stmt.where(AppRecord.content_type == normalized_type)

    if filters.developer_name:
        stmt = stmt.where(AppRecord.developer_name.ilike(f"%{filters.developer_name.strip()}%"))

    if filters.app_name:
        stmt = stmt.where(AppRecord.app_name.ilike(f"%{filters.app_name.strip()}%"))

    if filters.genre:
        stmt = stmt.where(AppRecord.genre.ilike(f"%{filters.genre.strip()}%"))

    if filters.country:
        stmt = stmt.where(AppRecord.country == filters.country.lower())

    date_clause = build_date_clause(
        AppRecord.last_update_date,
        comparison_mode=filters.comparison_mode,
        year=filters.year,
        month=filters.month,
        day=filters.day,
        exact_date=filters.exact_date,
        start_date=filters.start_date,
        end_date=filters.end_date,
    )
    if date_clause is not None:
        stmt = stmt.where(date_clause)

    sort_column = {
        SortByEnum.OLDEST_UPDATE: AppRecord.last_update_date,
        SortByEnum.NEWEST_UPDATE: AppRecord.last_update_date,
        SortByEnum.APP_NAME: AppRecord.app_name,
        SortByEnum.DEVELOPER_NAME: AppRecord.developer_name,
        SortByEnum.STALE_DAYS: AppRecord.stale_days,
    }[filters.sort_by]

    if filters.sort_by == SortByEnum.NEWEST_UPDATE:
        ordering = sort_column.desc().nullslast() if filters.sort_order == "desc" else sort_column.asc().nullslast()
    elif filters.sort_by == SortByEnum.STALE_DAYS:
        ordering = sort_column.desc().nullslast() if filters.sort_order == "desc" else sort_column.asc().nullslast()
    else:
        ordering = sort_column.asc().nullslast() if filters.sort_order == "asc" else sort_column.desc().nullslast()

    return stmt.order_by(ordering, AppRecord.id.desc())


def serialize_app(record: AppRecord) -> AppResult:
    stale_days = compute_stale_days(record.last_update_date)
    developer_phone_display = record.developer_phone or (
        "Not publicly listed" if record.store == StoreEnum.GOOGLE_PLAY else "No public phone found"
    )
    return AppResult(
        id=record.id,
        app_name=record.app_name,
        store=record.store,
        content_type=record.content_type,
        genre=record.genre,
        developer_name=record.developer_name,
        last_update_date=record.last_update_date,
        stale_days=stale_days,
        support_email=record.support_email,
        developer_website=record.developer_website,
        developer_phone=record.developer_phone,
        developer_phone_display=developer_phone_display,
        developer_address=record.developer_address,
        store_url=record.store_url,
        icon_url=record.icon_url,
        country=record.country,
        support_url=record.support_url,
        privacy_url=record.privacy_url,
        contact_source=record.contact_source,
        scan_status=record.scan_status,
        last_scanned_at=record.last_scanned_at,
    )


def list_results(db: Session, filters: ResultsQuery):
    stmt = build_results_query(filters)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    records = db.scalars(
        stmt.offset((filters.page - 1) * filters.page_size).limit(filters.page_size)
    ).all()
    return [serialize_app(record) for record in records], total


def get_result_details(db: Session, app_id: int) -> AppDetailsResponse | None:
    record = db.scalar(
        select(AppRecord)
        .options(selectinload(AppRecord.scans))
        .where(AppRecord.id == app_id)
    )
    if record is None:
        return None
    payload = serialize_app(record)
    return AppDetailsResponse(**payload.model_dump(), scans=list(record.scans))


def get_filter_options(db: Session) -> FilterOptionsResponse:
    developers = sorted(
        value
        for value in db.scalars(
            select(AppRecord.developer_name)
            .where(AppRecord.developer_name.is_not(None))
            .distinct()
            .order_by(AppRecord.developer_name)
        ).all()
        if value
    )
    genres = sorted(
        value
        for value in db.scalars(
            select(AppRecord.genre).where(AppRecord.genre.is_not(None)).distinct().order_by(AppRecord.genre)
        ).all()
        if value
    )
    countries = sorted(
        value
        for value in db.scalars(
            select(AppRecord.country).where(AppRecord.country.is_not(None)).distinct().order_by(AppRecord.country)
        ).all()
        if value
    )
    years = sorted(
        {
            record.year
            for record in db.execute(
                select(func.extract("year", AppRecord.last_update_date).label("year"))
                .where(AppRecord.last_update_date.is_not(None))
                .distinct()
            ).all()
            if record.year is not None
        }
    )
    return FilterOptionsResponse(
        developers=developers,
        genres=genres,
        countries=countries,
        years=[int(year) for year in years],
    )

