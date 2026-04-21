from __future__ import annotations

from uuid import uuid4

from fastapi import BackgroundTasks
from kombu.exceptions import OperationalError

from app.services.scan_service import run_rescan_job, run_scan_job
from app.worker.tasks import run_rescan_task, run_scan_task


def enqueue_scan(background_tasks: BackgroundTasks, payload: dict) -> tuple[str, str, str]:
    try:
        task = run_scan_task.delay(payload)
        return task.id, "queued", "Scan queued in the worker."
    except OperationalError:
        background_tasks.add_task(run_scan_job, payload)
        return str(uuid4()), "running", "Scan started in API background mode."


def enqueue_rescan(background_tasks: BackgroundTasks, app_id: int) -> tuple[str, str, str]:
    try:
        task = run_rescan_task.delay(app_id)
        return task.id, "queued", "Rescan queued in the worker."
    except OperationalError:
        background_tasks.add_task(run_rescan_job, app_id)
        return str(uuid4()), "running", "Rescan started in API background mode."
