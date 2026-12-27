# Deployment Guide

How to deploy CipherScope as a full stack — PostgreSQL, FastAPI backend,
background scan worker, and Next.js frontend — using Docker Compose.

## Prerequisites

- Docker Engine 24+ and Docker Compose v2
- A Linux host (WSL2 with Docker Desktop works)
- Ports free on the host: `8000` (API), `3000` (web), `15432` (PostgreSQL)

The backend and worker images are built from Python 3.12. The web image is
built from Node 20.

## 1. Configuration

Copy the environment template and edit it before the first start:

```bash
cp .env.example .env
```

Required variables:

| Variable | Purpose | Notes |
|---|---|---|
| `POSTGRES_USER` | Postgres username | Default `cipherscope` |
| `POSTGRES_PASSWORD` | Postgres password | Change from default |
| `POSTGRES_DB` | Postgres database | Default `cipherscope` |
| `SECRET_KEY` | JWT signing secret | Generate with `openssl rand -hex 32` |
| `ENVIRONMENT` | Development or production | In production, backend refuses to start with a placeholder `SECRET_KEY` |
| `FRONTEND_ORIGINS` | CORS allowlist | Comma-separated |
| `NEXT_PUBLIC_API_URL` | Backend URL the browser uses | E.g. `http://localhost:8000` |

Never commit .env. .gitignore excludes it, and only .env.example is
checked in.

## 2. First start

```bash
docker compose up -d --build
```

This starts four services:

- `db` — PostgreSQL 15, healthchecked via `pg_isready`
- `backend` — FastAPI, exposed on 8000, depends on `db` being healthy
- `worker` — background scanner, no exposed port, shares the upload volume with `backend`
- `web` — Next.js, exposed on 3000, depends on `backend`

Wait ~15 seconds. Then:

```bash
docker compose ps
```

All four should be Up. db and backend will show (healthy).

## 3. Run database migrations

The database starts empty. Run Alembic once:

```bash
docker compose run --rm backend alembic upgrade head
```

Expected:

```text
INFO  [alembic.runtime.migration] Running upgrade  -> 3f5bcc9579bd, Initial schema
```

## 4. Verify

```bash
curl -s http://localhost:8000/health          # {"status":"ok"}
curl -s http://localhost:8000/health/live     # {"status":"ok"}
curl -s http://localhost:8000/health/ready    # {"status":"ok"}
```

Open http://localhost:3000 in a browser, register a user, create a project,
upload a ZIP, and view the scan results.

Check the worker picked up the scan:

```bash
docker compose logs worker --tail 5
```

## 5. Updating

Pull new code, then rebuild and restart:

```bash
git pull
docker compose up -d --build
```

If the update includes a new migration:

```bash
docker compose run --rm backend alembic upgrade head
```

The database volume (postgres_data) and upload staging volume
(uploads_data) are preserved across docker compose up -d. Do not use
docker compose down -v unless you intend to wipe them.

## 6. Rotating the database password

PostgreSQL reads POSTGRES_PASSWORD only when the data directory is
first initialized. Changing it in .env after the volume exists does not
change the stored password.

To rotate:

```bash
docker compose exec db psql -U cipherscope -d cipherscope \
  -c "ALTER USER cipherscope WITH PASSWORD 'new-password';"
```

Then update .env to match and recreate backend and worker:

```bash
docker compose up -d --force-recreate backend worker
```

## 7. Stopping and cleaning up

- Stop containers, keep data: `docker compose down`
- Stop and remove the database volume: `docker compose down -v` — wipes all data

## 8. Production checklist

Before exposing CipherScope to untrusted networks:

- □ `ENVIRONMENT=production` set in `.env`
- □ `SECRET_KEY` is a real random value, not the placeholder
- □ `POSTGRES_PASSWORD` is a real random value
- □ `FRONTEND_ORIGINS` is restricted to the real frontend origin(s)
- □ `NEXT_PUBLIC_API_URL` points to the public backend URL
- □ TLS termination is provided by a reverse proxy (not bundled)
- □ Rate limiter is single-instance only — do not scale backend behind a
  shared load balancer without replacing it with a distributed limiter
- □ Database backups are scheduled (see docs/operations.md)

## What is not included

- Reverse proxy / TLS termination
- Kubernetes manifests
- Cloud-provider-specific deployment guides
- Automated backup scheduling

These are listed as out-of-scope for M6 in
specs/006-production-readiness/spec.md §11.
