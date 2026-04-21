from __future__ import annotations

import csv
import io

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.enums import ComparisonModeEnum, ContentTypeFilterEnum, SortByEnum, StoreFilterEnum
from app.db.session import get_db
from app.schemas.api import (
    AppDetailsResponse,
    DemoSeedResponse,
    FilterOptionsResponse,
    PaginatedResults,
    ResultsQuery,
    ScanQueueResponse,
    ScanRequest,
)
from app.services.demo_seed import seed_demo_data
from app.services.enqueue import enqueue_rescan, enqueue_scan
from app.services.query_service import get_filter_options, get_result_details, list_results

router = APIRouter()


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@router.post("/scan", response_model=ScanQueueResponse, status_code=202)
def queue_scan(payload: ScanRequest, background_tasks: BackgroundTasks):
    task_id, status, message = enqueue_scan(background_tasks, payload.model_dump(mode="json"))
    return ScanQueueResponse(
        task_id=task_id,
        status=status,
        message=f"{message} Discovery is seed-driven and uses public store/search pages only.",
    )


@router.get("/results", response_model=PaginatedResults)
def get_results(
    store: StoreFilterEnum = Query(default=StoreFilterEnum.BOTH),
    content_type: ContentTypeFilterEnum = Query(default=ContentTypeFilterEnum.GAMES),
    developer_name: str | None = Query(default=None),
    app_name: str | None = Query(default=None),
    genre: str | None = Query(default=None),
    country: str | None = Query(default=None),
    comparison_mode: ComparisonModeEnum = Query(default=ComparisonModeEnum.BEFORE),
    year: int | None = Query(default=None, ge=2008, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    exact_date: str | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    sort_by: SortByEnum = Query(default=SortByEnum.OLDEST_UPDATE),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    filters = ResultsQuery.model_validate(
        {
            "store": store,
            "content_type": content_type,
            "developer_name": developer_name,
            "app_name": app_name,
            "genre": genre,
            "country": country,
            "comparison_mode": comparison_mode,
            "year": year,
            "month": month,
            "day": day,
            "exact_date": exact_date,
            "start_date": start_date,
            "end_date": end_date,
            "sort_by": sort_by,
            "sort_order": sort_order,
            "page": page,
            "page_size": page_size,
        }
    )
    try:
        items, total = list_results(db, filters)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return PaginatedResults(items=items, total=total, page=page, page_size=page_size)


@router.get("/results/{app_id}", response_model=AppDetailsResponse)
def get_result(app_id: int, db: Session = Depends(get_db)):
    result = get_result_details(db, app_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Result not found.")
    return result


@router.get("/filters/options", response_model=FilterOptionsResponse)
def filters_options(db: Session = Depends(get_db)):
    return get_filter_options(db)


@router.post("/demo/seed", response_model=DemoSeedResponse)
def seed_demo(db: Session = Depends(get_db)):
    created_or_updated = seed_demo_data(db)
    return DemoSeedResponse(
        created_or_updated=created_or_updated,
        message="Demo data loaded. The dashboard can now be explored immediately.",
    )


@router.get("/export/json")
def export_json(
    store: StoreFilterEnum = Query(default=StoreFilterEnum.BOTH),
    content_type: ContentTypeFilterEnum = Query(default=ContentTypeFilterEnum.GAMES),
    developer_name: str | None = Query(default=None),
    app_name: str | None = Query(default=None),
    genre: str | None = Query(default=None),
    country: str | None = Query(default=None),
    comparison_mode: ComparisonModeEnum = Query(default=ComparisonModeEnum.BEFORE),
    year: int | None = Query(default=None, ge=2008, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    exact_date: str | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    sort_by: SortByEnum = Query(default=SortByEnum.OLDEST_UPDATE),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
):
    filters = ResultsQuery.model_validate(
        {
            "store": store,
            "content_type": content_type,
            "developer_name": developer_name,
            "app_name": app_name,
            "genre": genre,
            "country": country,
            "comparison_mode": comparison_mode,
            "year": year,
            "month": month,
            "day": day,
            "exact_date": exact_date,
            "start_date": start_date,
            "end_date": end_date,
            "sort_by": sort_by,
            "sort_order": sort_order,
            "page": 1,
            "page_size": 500,
        }
    )
    items, total = list_results(db, filters)
    return JSONResponse(
        content={"items": [item.model_dump(mode="json") for item in items], "total": total}
    )


@router.get("/export/csv")
def export_csv(
    store: StoreFilterEnum = Query(default=StoreFilterEnum.BOTH),
    content_type: ContentTypeFilterEnum = Query(default=ContentTypeFilterEnum.GAMES),
    developer_name: str | None = Query(default=None),
    app_name: str | None = Query(default=None),
    genre: str | None = Query(default=None),
    country: str | None = Query(default=None),
    comparison_mode: ComparisonModeEnum = Query(default=ComparisonModeEnum.BEFORE),
    year: int | None = Query(default=None, ge=2008, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    exact_date: str | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    sort_by: SortByEnum = Query(default=SortByEnum.OLDEST_UPDATE),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
):
    filters = ResultsQuery.model_validate(
        {
            "store": store,
            "content_type": content_type,
            "developer_name": developer_name,
            "app_name": app_name,
            "genre": genre,
            "country": country,
            "comparison_mode": comparison_mode,
            "year": year,
            "month": month,
            "day": day,
            "exact_date": exact_date,
            "start_date": start_date,
            "end_date": end_date,
            "sort_by": sort_by,
            "sort_order": sort_order,
            "page": 1,
            "page_size": 500,
        }
    )
    items, _total = list_results(db, filters)

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(items[0].model_dump().keys()) if items else ["id"])
    writer.writeheader()
    for item in items:
        writer.writerow(item.model_dump(mode="json"))

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="appshelf-results.csv"'},
    )


@router.post("/rescan/{app_id}", response_model=ScanQueueResponse, status_code=202)
def rescan_app(app_id: int, background_tasks: BackgroundTasks):
    task_id, status, message = enqueue_rescan(background_tasks, app_id)
    return ScanQueueResponse(
        task_id=task_id,
        status=status,
        message=message,
    )
