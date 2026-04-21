from __future__ import annotations

from app.services.scan_service import run_rescan_job, run_scan_job
from app.worker.celery_app import celery_app


@celery_app.task(name="scan.run")
def run_scan_task(payload: dict) -> dict[str, int]:
    return run_scan_job(payload)


@celery_app.task(name="scan.rescan")
def run_rescan_task(app_id: int) -> dict[str, int]:
    return run_rescan_job(app_id)

