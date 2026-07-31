# BD25 Crowd Insights

BD25 Crowd Insights is a full-stack supplementary-assessment application for securely importing, validating, storing, analysing, visualising and exporting Bradford city-centre footfall data.

This repository currently contains the working project foundation: a React/Vite front end, a FastAPI back end, SQLAlchemy/Alembic database setup, Docker Compose infrastructure, linting, formatting and tests. The implemented vertical slice proves that the front end starts, the API starts, the front end can call the API health endpoint, the database connection works and a migration can be applied.

## Stack

- Front end: React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Recharts, Vitest and React Testing Library
- Back end: FastAPI, SQLAlchemy, Pydantic Settings, Alembic, Pytest, Ruff and structured logging
- Database: PostgreSQL for full-stack local execution, SQLite fallback for lightweight API development/tests
- Infrastructure: Docker Compose with API, frontend, PostgreSQL and persistent database volume

## Setup

Copy the example environment file before running local services:

```powershell
Copy-Item .env.example .env
```

Install back-end dependencies:

```powershell
cd backend
python -m pip install -e ".[dev]"
```

Install front-end dependencies:

```powershell
cd frontend
npm install
```

## Local Development

Run the API with SQLite fallback:

```powershell
cd backend
$env:DATABASE_URL="sqlite+pysqlite:///./bd25_local.db"
$env:SECRET_KEY="<choose-a-local-secret>"
alembic upgrade head
uvicorn app.main:app --reload
```

Run the front end:

```powershell
cd frontend
npm run dev
```

The front end expects the API at `http://127.0.0.1:8000` by default. Override with `VITE_API_BASE_URL`.

## Local Demo Accounts

For a quick local demonstration with the supplied dataset, run:

```powershell
cd backend
$env:DATABASE_URL="sqlite+pysqlite:///./bd25_local.db"
python -m app.scripts.prepare_demo
```

This creates local-only demo accounts and imports `data/raw/city_centre_footfall.csv`.

```text
Administrator: admin@example.test / local-admin-password
Analyst: analyst@example.test / local-analyst-password
Viewer: viewer@example.test / local-viewer-password
```

For a non-demo setup, seed users only when explicitly enabled through environment variables. Set `SEED_DEMO_ACCOUNTS=true` plus the relevant `DEMO_*_EMAIL` and `DEMO_*_PASSWORD` pairs, then run `python -m app.scripts.seed_demo`.

Authentication uses an HTTP-only `bd25_session` cookie by default. Set `AUTH_COOKIE_SECURE=true` when serving over HTTPS. Local login protection allows five failed attempts per email/IP key in a 15-minute window by default; tune `LOGIN_RATE_LIMIT_ATTEMPTS` and `LOGIN_RATE_LIMIT_WINDOW_SECONDS` for the deployment environment.

## CSV Import API Workflow

The upload workflow is API-first in this phase; the final front-end upload page is not built yet.

1. Log in as an Analyst or Administrator:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/login -SessionVariable session -ContentType "application/json" -Body '{"email":"analyst@example.test","password":"<password>"}'
```

2. Preview validation without importing:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/datasets/validate -WebSession $session -Form @{ file = Get-Item "..\data\raw\city_centre_footfall.csv" }
```

3. Import after reviewing warnings:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/datasets/import -WebSession $session -Form @{ file = Get-Item "..\data\raw\city_centre_footfall.csv" }
```

If the same file checksum already exists, the API returns `409 DUPLICATE_DATASET`. Re-send with `?confirm_duplicate=true` only when the duplicate import is intentional.

Additional endpoints:

- `GET /api/v1/datasets`
- `GET /api/v1/datasets/{dataset_id}`
- `GET /api/v1/datasets/{dataset_id}/issues`

The default upload limit is `CSV_UPLOAD_MAX_BYTES=5000000`.

## Docker Compose

Run the full stack with PostgreSQL:

```powershell
docker compose up --build
```

Services:

- Front end: `http://localhost:5173`
- API: `http://localhost:8000`
- API health: `http://localhost:8000/api/v1/health`
- PostgreSQL: `localhost:5432`

## Verification Commands

Back end:

```powershell
cd backend
ruff format --check .
ruff check .
pytest
alembic upgrade head
```

Front end:

```powershell
cd frontend
npm run format:check
npm run lint
npm test -- --run
npm run build
```

## Important Notes

- Do not commit real credentials or secrets.
- Use `.env.example` as the template for local configuration.
- The original raw dataset in `data/raw/` must not be altered.
- Application features beyond the foundation health/database slice and database layer are intentionally not implemented yet.
- Authentication, logout, current-user lookup, password change, role checks, CSV validation and CSV import are implemented in the API. Dataset analytics features remain intentionally minimal until the next implementation phase.
