# M6 — Production Readiness Specification

**Status:** Draft
**Depends on:** All prior milestones (M1–M5)
**Verification:** deployment reproducibility + CI + operational docs

## 1. Objective

Make CipherScope deployable as a reproducible, secure, observable system. M6
adds no new product features. It covers everything required to run the
existing stack outside a developer machine: containerization, continuous
integration, secret management, logging, health checks, backup procedures,
and operational documentation.

## 2. Scope

M6 covers five areas:

1. **Containerization** — Dockerfiles for backend, worker, and web; a
   complete `docker-compose.yml` that runs the full stack.
2. **CI** — GitHub Actions running tests, lint, typecheck, and dependency
   scanning on every push and pull request.
3. **Observability** — structured logs, health endpoints, and documented
   metrics.
4. **Security hardening** — non-root containers, secret management, and
   dependency scanning.
5. **Documentation** — deployment, backup/recovery, architecture overview,
   ADRs, and a root CHANGELOG.

## 3. Containerization

### 3.1 Backend image (`backend/Dockerfile`)

- Base: `python:3.12-slim`
- Non-root user (`app`, UID 1000)
- Installs local packages from `packages/scanner` and `packages/assessment`
  before installing `backend`
- Does not bake secrets into the image
- Exposes port 8000
- Includes a `HEALTHCHECK` instruction hitting `/health`

### 3.2 Worker image

- Same base and user as the backend
- Entry point runs `python -m app.workers.scanner_worker`
- Restricted filesystem: only `/tmp/cipherscope_uploads` writable
- No HTTP port exposed

### 3.3 Web image (`apps/web/Dockerfile`)

- Multi-stage build: `node:20-alpine` builder → `node:20-alpine` runner
- Runs `next build` in the builder stage, copies the built output
- Non-root user
- Exposes port 3000
- Environment variable `NEXT_PUBLIC_API_URL` controls the backend base URL

### 3.4 Full stack `docker-compose.yml`

- Services: `db`, `backend`, `worker`, `web`
- `db`: PostgreSQL 15, named volume for persistence
- `backend`: depends on `db`, reads secrets from environment, exposes 8000
- `worker`: depends on `db` and `backend`, no public port
- `web`: depends on `backend`, exposes 3000
- Named volumes for database data
- Healthchecks for `db` and `backend`

### 3.5 Port conflict avoidance

The existing dev `docker-compose.yml` maps PostgreSQL to host port 15432 to
avoid conflicts. The production compose file preserves this convention and
documents it.

## 4. Configuration and secrets

- All secrets come from a `.env` file that is never committed
- `.env.example` documents every required variable:
  - `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
  - `DATABASE_URL`
  - `SECRET_KEY`
  - `NEXT_PUBLIC_API_URL`
- `.gitignore` already excludes `.env` and `.env.*`
- The backend must **fail fast** if `SECRET_KEY` is the default development
  value in production (`ENVIRONMENT=production`)

## 5. GitHub Actions CI

Two workflows:

### 5.1 `test.yml`

Triggers: push to `main`, pull requests.

Runs in parallel jobs:

- **scanner** — `pytest`, `ruff check .`, `mypy src` in `packages/scanner`
- **assessment** — `pytest`, `ruff check .`, `mypy src` in `packages/assessment`
- **bench** — `pytest`, `ruff check .`, `mypy src` in `packages/crypto_bench`
- **backend** — spins up a PostgreSQL service container, runs `alembic upgrade head`, `pytest`, `ruff check .`, `mypy app` in `backend`
- **web** — `npm ci`, `npm run build` in `apps/web`

Each job must pass for the workflow to succeed.

### 5.2 `security.yml`

Triggers: push to `main`, weekly schedule.

- **Dependency review** on pull requests (GitHub's built-in action)
- **pip-audit** for Python dependencies in all packages
- **npm audit** for the web frontend
- **Docker image scan** via `aquasecurity/trivy-action` once images are built

## 6. Observability

### 6.1 Health endpoints

- `GET /health` — returns `{"status":"ok"}` when the API can reach the DB
- `GET /health/live` — process liveness (no DB check)
- `GET /health/ready` — readiness (DB check)

### 6.2 Structured logging

Backend and worker logs use structured JSON via a lightweight formatter:

- Each log line includes `timestamp`, `level`, `logger`, `message`, and
  `request_id` (when present).
- Uploaded source, evidence strings, and secrets are **never logged**.
- The M1 evidence sanitizer is reused for any log line that might contain
  user-supplied content.

### 6.3 Metrics to document

The following are exposed via `/health` metadata or documented for future
Prometheus integration:

- scan count by status
- scan duration
- worker poll interval
- API request count by route

No Prometheus client is required in M6. The metrics are documented as
available signals; formal instrumentation is deferred.

## 7. Security hardening

- **Non-root containers** for backend, worker, web
- **Read-only root filesystem** where possible (worker writable only to its
  upload directory)
- **`SECRET_KEY` enforcement** in production mode
- **CORS** limited to the configured frontend origin
- **Rate limiting** on `/auth/login` and `/auth/register` (simple in-memory
  limiter; documented as non-distributed)
- **Password minimum length** enforced in `UserCreate` (≥ 8 characters)
- **Upload size limit** already enforced (50 MB); documented
- **Dependency scanning** via CI (§5.2)

## 8. Backup and recovery

Documented procedure:

- **Database:** `docker exec cipherscope-db-1 pg_dump -U cipherscope cipherscope > backup.sql`
  run on a schedule (cron, or manual for MVP).
- **Restore:** `docker exec -i cipherscope-db-1 psql -U cipherscope cipherscope < backup.sql`
- **Uploaded archives:** not persisted beyond scan lifetime by design; the
  temp directory is cleaned on scan completion.
- **Findings and assessments:** stored in PostgreSQL, covered by DB backup.
- **Recovery objective:** documented as "RPO = last dump; RTO = restore time
  of the dump".

## 9. Documentation deliverables

- `docs/deployment.md` — how to deploy the full stack, environment variables,
  health checks, and update procedure
- `docs/operations.md` — log locations, health endpoints, backup/restore,
  troubleshooting
- `docs/architecture.md` — one-page overview of all five milestones and how
  they fit together
- `docs/decisions/` — at least three ADRs:
  - `0001-monorepo-layout.md`
  - `0002-async-sqlalchemy-and-database-backed-worker.md`
  - `0003-openssl-over-liboqs-for-benchmarks.md`
- `backend/README.md` — backend-specific setup and worker instructions
- `CHANGELOG.md` — root-level history covering M1–M5
- Updated root `README.md` — reference deployment docs, M6 marked Complete

## 10. Acceptance criteria (master spec §13, M6)

- [ ] Application can be deployed through documented procedures
- [ ] Secrets are not committed to source control
- [ ] Database migrations work in deployment
- [ ] Workers operate with restricted permissions (non-root)
- [ ] Health checks are available (`/health`, `/health/live`, `/health/ready`)
- [ ] Logs are useful and sanitized
- [ ] Backup and recovery procedures are documented
- [ ] Security checks pass (CI security workflow green)
- [ ] Deployment is reproducible (compose up → working stack)
- [ ] CI green on all packages
- [ ] All docs listed in §9 exist and are accurate

## 11. Explicitly out of scope

- Kubernetes manifests
- Cloud provider-specific deployment guides (AWS/GCP/Azure)
- Prometheus + Grafana stack
- Distributed rate limiting (Redis-backed)
- Enterprise SSO
- Automatic database backup scheduling (cron job is documented, not shipped)

These remain roadmap items per master spec §15.

## 12. Learning objectives

- Containerize a Python monorepo where packages are installed via local
  editable paths.
- Build multi-stage Dockerfiles to keep runtime images small.
- Run a Python background worker alongside an API in the same compose stack.
- Write GitHub Actions workflows with service containers (PostgreSQL).
- Distinguish liveness from readiness probes.
- Design structured logging that respects the M1 sanitization contract.
- Write ADRs that explain non-obvious decisions.
