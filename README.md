# AppShelf AI

AppShelf AI is a production-ready monorepo for discovering mobile apps and games on Google Play and the Apple App Store that have not been updated since a user-selected date. The dashboard is intentionally generic: users can filter by year, month, optional day, exact date, or date range, switch between apps, games, or both, and export the current dataset without relying on hardcoded year buttons.

## Stack

- Frontend: Next.js 16.2.4 + TypeScript
- Backend: FastAPI + SQLAlchemy + Alembic
- Worker queue: Celery + Redis
- Database: PostgreSQL
- Scraping: Playwright + BeautifulSoup + lxml
- Local orchestration: Docker Compose
- CI: GitHub Actions
- Deployment split:
  - `apps/web` -> Vercel
  - `apps/api` + `apps/worker` + PostgreSQL/Redis -> Railway

## Monorepo layout

```text
apps/
  api/         FastAPI API, SQLAlchemy models, Alembic, scrapers, tests
  web/         Next.js dashboard
  worker/      Worker Dockerfile for Railway/Celery deployment
packages/
  shared/      Shared TypeScript filter/result contracts for the web app
infra/
  scripts/     Local startup scripts used by Docker Compose
.github/
  workflows/   CI and optional Docker validation
```

## Core product behavior

- Generic date filtering engine:
  - `before`
  - `after`
  - `on`
  - `between`
- Partial date semantics:
  - `year only` applies to the whole year
  - `year + month` applies to the full month
  - `year + month + day` applies to the exact date
  - `exact_date` overrides partial year/month/day selection
- Content switching:
  - apps only
  - games only
  - both apps and games
- URL-persisted filters for shareable views
- Local saved presets in the browser
- CSV and JSON export
- Rescan queue action per app
- Contact-source tracking and safe null handling for missing fields
- Demo dataset bootstrap for fresh deployments
- Scan/rescan queue fallback when Redis/Celery is unavailable

## Local setup

### Option 1: Docker Compose

1. Copy the environment template if you want a local `.env` file:

   ```bash
   cp .env.example .env
   ```

2. Start the full stack:

   ```bash
   docker compose up --build
   ```

3. Run migrations and seed demo data inside the API container if you want immediate sample rows:

   ```bash
   docker compose exec api sh -lc 'cd /app/apps/api && python scripts/seed_demo_data.py'
   ```

4. Open:
   - Web: `http://localhost:3000`
   - API docs: `http://localhost:8000/docs`

### Option 2: Run services directly

1. Install the frontend workspace:

   ```bash
   npm install
   ```

2. Install the backend in a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -e "apps/api[dev]"
   python -m playwright install chromium
   ```

3. Start PostgreSQL and Redis, or point `DATABASE_URL` and `REDIS_URL` at existing instances.

4. Run migrations and seed data:

   ```bash
   cd apps/api
   alembic upgrade head
   python scripts/seed_demo_data.py
   ```

5. Start each process:

   ```bash
   npm run dev --workspace apps/web
   ```

   ```bash
   cd apps/api
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

   ```bash
   cd apps/api
   celery -A app.worker.celery_app.celery_app worker --loglevel=info --queues=default
   ```

## Migrations and seed commands

```bash
cd apps/api
alembic upgrade head
python scripts/seed_demo_data.py
```

## API surface

- `GET /health`
- `POST /scan`
- `GET /results`
- `GET /results/{id}`
- `GET /filters/options`
- `POST /demo/seed`
- `GET /export/csv`
- `GET /export/json`
- `POST /rescan/{id}`

`/results` supports:

- `store`
- `content_type`
- `developer_name`
- `app_name`
- `genre`
- `country`
- `comparison_mode`
- `year`
- `month`
- `day`
- `exact_date`
- `start_date`
- `end_date`
- `sort_by`
- `sort_order`
- `page`
- `page_size`

## Environment variables

Core variables used locally and in deployment:

| Variable | Required | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | web | Public base URL for the FastAPI service |
| `DATABASE_URL` | api, worker | PostgreSQL connection string |
| `REDIS_URL` | api, worker | Celery broker/result backend |
| `PORT` | api | Railway/Vercel-style runtime port binding |
| `CORS_ORIGINS` | api | Comma-separated allowed frontend origins |
| `SCRAPER_CACHE_DIR` | api, worker | Cache directory for fetched public responses |
| `RAW_SNAPSHOT_DIR` | api, worker | HTML snapshot output path for scans |
| `SCAN_DEFAULT_LIMIT` | api, worker | Default targeted discovery limit |
| `SCRAPER_RATE_LIMIT_MS` | api, worker | Delay between public requests |
| `PLAYWRIGHT_HEADLESS` | api, worker | Headless browser toggle |

`.env.example` contains a working local baseline for Docker Compose.

## GitHub Actions

Two workflows are included:

- [`.github/workflows/ci.yml`](./.github/workflows/ci.yml)
  - frontend lint + build
  - backend lint + tests
- [`.github/workflows/docker-validate.yml`](./.github/workflows/docker-validate.yml)
  - manual workflow-dispatch image build validation for `web`, `api`, and `worker`

## Vercel deployment

Use the same GitHub repo and configure the Vercel project with:

- Framework preset: `Next.js`
- Root directory: `apps/web`
- Install command: `npm install`
- Build command: `npm run build --workspace apps/web`
- Output command: leave default for Next.js

Required Vercel environment variables:

- `NEXT_PUBLIC_API_BASE_URL=https://<your-railway-api-domain>`

## Railway deployment

Create separate Railway services from the same GitHub repo:

### API service

- Root repo: `moaazafzal/AppShelf-AI`
- Dockerfile path: `apps/api/Dockerfile`
- Runtime port: Railway injects `PORT`, and the container already binds to `${PORT:-8000}`

Startup behavior:

- Runs `alembic upgrade head`
- Starts `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

### Worker service

- Root repo: `moaazafzal/AppShelf-AI`
- Dockerfile path: `apps/worker/Dockerfile`

Startup behavior:

- Starts `celery -A app.worker.celery_app.celery_app worker --loglevel=info --queues=default`

### Railway add-ons

- PostgreSQL service for `DATABASE_URL`
- Redis service for `REDIS_URL`

Recommended Railway environment variables:

- `DATABASE_URL`
- `REDIS_URL`
- `CORS_ORIGINS=https://<your-vercel-domain>`
- `PLAYWRIGHT_HEADLESS=true`
- `SCRAPER_CACHE_DIR=/app/apps/api/scraper_cache`
- `RAW_SNAPSHOT_DIR=/app/apps/api/raw_snapshots`
- `SCAN_DEFAULT_LIMIT=25`
- `SCRAPER_RATE_LIMIT_MS=1200`

## Notes on scraping and compliance

- The scrapers are restricted to public pages and public lookup/search endpoints.
- No login-required sources are used.
- App discovery is intentionally seed-driven through public search/category inputs rather than pretending to index an entire app store.
- Missing public contact data is stored as `null` and surfaced safely in the UI.
- Apple phone discovery only checks publicly linked support or developer pages.

## Useful commands

```bash
npm run lint --workspace apps/web
npm run build --workspace apps/web
```

```bash
cd apps/api
python -m ruff check app tests scripts
pytest
```
