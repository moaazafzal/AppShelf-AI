#!/usr/bin/env sh
set -eu

cd /app/apps/api
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --reload

