# CipherScope Backend

FastAPI backend, PostgreSQL persistence, and background scan worker for
CipherScope.

## What this package does

- JWT authentication (register, login, `/auth/me`)
- Project CRUD, scoped to the owning user
- ZIP upload with safe extraction (`app/services/archive.py`)
- Scan orchestration via a database-backed worker
- Persists M1 findings and M2 assessments in PostgreSQL
- Exposes results for the frontend

The backend imports `cipherscope-scanner` and `cipherscope-assessment` as
libraries. It does not reimplement detection or assessment logic.

## Structure

```text
backend/
├── app/
│ ├── api/
│ │ ├── deps.py get_current_user dependency
│ │ └── v1/
│ │ ├── auth.py /auth/*
│ │ ├── projects.py /projects/*
│ │ └── scans.py /projects/{id}/scans, /scans/*
│ ├── core/
│ │ ├── config.py Settings (pydantic-settings)
│ │ ├── database.py async engine, session, Base
│ │ ├── logging.py JSON formatter + request_id contextvar
│ │ ├── rate_limit.py in-memory fixed-window limiter
│ │ └── security.py bcrypt hashing, JWT encode/decode
│ ├── models/ SQLAlchemy 2.x models
│ ├── schemas/ Pydantic request/response models
│ ├── services/
│ │ └── archive.py safe ZIP extraction
│ ├── workers/
│ │ └── scanner_worker.py background scan runner
│ └── main.py app entry point
├── alembic/ migrations
├── tests/ API integration tests
├── Dockerfile API image
├── Dockerfile.worker worker image
└── pyproject.toml
```

## Local development

### Prerequisites

- Python 3.11+ (3.14 is what this repo was developed on)
- PostgreSQL reachable on `localhost:15432` (see root `docker-compose.yml`)

### Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate

# Local M1/M2 packages must be installed first
pip install -e ../packages/scanner
pip install -e ../packages/assessment
pip install -e ".[dev]"
```

## Environment

The backend reads configuration from environment variables and a .env
file in the current working directory. The defaults in app/core/config.py
point at localhost:15432.

Minimum variables for local development:

```text
DATABASE_URL=postgresql+asyncpg://cipherscope:cipherscope@localhost:15432/cipherscope
SECRET_KEY=dev-secret-key-do-not-use-in-prod
ENVIRONMENT=development
```

See the repo-root .env.example for the full list.

## Database

Start PostgreSQL (from the repo root):

```bash
docker compose up -d db
```

Run migrations:

```bash
cd backend
alembic upgrade head
```

To add a migration after editing models:

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

## Run the API

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --port 8000
```

OpenAPI docs at http://localhost:8000/docs.

Health endpoints:

- `GET /health` — DB-aware health check
- `GET /health/live` — process liveness
- `GET /health/ready` — DB readiness (used by Docker HEALTHCHECK)

## Run the worker

In a separate terminal:

```bash
cd backend
source .venv/bin/activate
python -m app.workers.scanner_worker
```

The worker polls the scans table every 2 seconds for pending jobs,
runs cipherscope_scanner on the extracted upload, then
cipherscope_assessment, and persists the results.

## Tests

```bash
cd backend
source .venv/bin/activate
pytest -q
```

Tests use the DATABASE_URL from settings and drop/recreate all tables
between tests. They point at localhost:15432 by default. Ensure the
Docker db service is running, or set DATABASE_URL to a test-only
database before running pytest.

## Quality gates

```bash
ruff check .
mypy app
```

Both must be clean before opening a PR.

## Configuration reference

All settings live in app/core/config.py and are read from the environment
(or .env).

| Setting | Default | Notes |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://cipherscope:cipherscope@localhost:15432/cipherscope` | Asyncpg URL |
| `SECRET_KEY` | `placeholder` | Must be replaced in production |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` (24h) | Token lifetime |
| `ENVIRONMENT` | `development` | Production refuses the placeholder `SECRET_KEY` |
| `FRONTEND_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated CORS allowlist |

## Security notes

Passwords are hashed with bcrypt. Plaintext passwords are never stored
or logged.

Uploaded archives are extracted with path-traversal, size, file-count,
and symlink checks. See app/services/archive.py.

No scanned file is executed or imported.

Uploaded source is never logged. Only counts, request metadata, and
status transitions appear in logs.

Rate limiting on /auth/login and /auth/register is in-memory and
single-instance. See docs/operations.md for details.

The worker runs as a non-root user (app, UID 1000) in the Docker image.

## Deployment

See docs/deployment.md for the full-stack
deployment guide and docs/operations.md for
day-two operations.
