FROM python:3.12-slim-bookworm AS base
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
WORKDIR /app

RUN apt-get update \
	&& apt-get install -y --no-install-recommends curl libnss3 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libgtk-3-0 libasound2 \
	&& rm -rf /var/lib/apt/lists/*

COPY apps/api /app/apps/api
RUN pip install --upgrade pip \
	&& pip install -e /app/apps/api[dev] \
	&& python -m playwright install --with-deps chromium

FROM base AS dev
COPY . /app
CMD ["sh", "/app/infra/scripts/start-api.sh"]

FROM base AS production
COPY . /app
RUN pip install -e /app/apps/api
WORKDIR /app/apps/api
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
