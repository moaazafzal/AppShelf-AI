#!/usr/bin/env sh
set -eu

cd /app/apps/api
celery -A app.worker.celery_app.celery_app worker --loglevel=info --queues=default

