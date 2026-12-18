# M6 Task Tracker

**Status:** In progress

## Block 6.1 — Containerization

- [ ] `.dockerignore` at repo root (excludes `.venv`, `node_modules`, `.next`, caches)
- [ ] `backend/Dockerfile` — API image, non-root user, healthcheck, port 8000
- [ ] `backend/Dockerfile.worker` — worker image, non-root user, no exposed port
- [ ] `apps/web/Dockerfile` — multi-stage Next.js build, non-root user, port 3000
- [ ] `apps/web/.dockerignore`

## Block 6.2 — Full-stack compose

- [ ] `.env.example` at repo root with every required variable
- [ ] `docker-compose.yml` expanded to `db`, `backend`, `worker`, `web`
- [ ] `db` healthcheck (`pg_isready`)
- [ ] `backend` healthcheck (`/health`)
- [ ] `depends_on: condition: service_healthy` for backend and worker
- [ ] Named volume for database data
- [ ] `web` depends on `backend`
- [ ] Port conflict conventions documented (PostgreSQL on 15432)

## Block 6.3 — Backend runtime hardening

- [ ] `ENVIRONMENT` setting (`development` / `production`)
- [ ] Fail fast if `SECRET_KEY` is default in production
- [ ] `GET /health/live` (process liveness, no DB)
- [ ] `GET /health/ready` (DB `SELECT 1`, 503 on failure)
- [ ] Structured JSON logging formatter
- [ ] `request_id` contextvar + middleware
- [ ] In-memory rate limiter on `/auth/login` and `/auth/register`
- [ ] `password` minimum length 8 in `UserCreate`
- [ ] `CORS` origins driven by `FRONTEND_ORIGINS` setting
- [ ] Tests for health endpoints, password rule, rate limiter, secret enforcement

## Block 6.4 — GitHub Actions CI

- [ ] `.github/workflows/test.yml`
  - [ ] scanner job (pytest, ruff, mypy)
  - [ ] assessment job (pytest, ruff, mypy)
  - [ ] bench job (pytest, ruff, mypy)
  - [ ] backend job (Postgres service, `alembic upgrade head`, pytest, ruff, mypy)
  - [ ] web job (`npm ci`, `npm run build`)
- [ ] `.github/workflows/security.yml`
  - [ ] dependency review on pull requests
  - [ ] `pip-audit` across packages
  - [ ] `npm audit` for web
  - [ ] Trivy image scan (once images are buildable)

## Block 6.5 — Documentation

- [ ] `docs/deployment.md` — full-stack deployment steps, env vars, update procedure
- [ ] `docs/operations.md` — logs, health endpoints, backup/restore, troubleshooting
- [ ] `docs/architecture.md` — one-page overview across M1–M5
- [ ] `docs/decisions/0001-monorepo-layout.md`
- [ ] `docs/decisions/0002-async-sqlalchemy-and-database-backed-worker.md`
- [ ] `docs/decisions/0003-openssl-over-liboqs-for-benchmarks.md`
- [ ] `backend/README.md` — backend setup, worker, migrations
- [ ] `CHANGELOG.md` — root-level, M1–M5 history
- [ ] Root `README.md` — link deployment docs, mark M6 Complete
- [ ] `Makefile` — `install` target covers all packages + web; add `docker-up` / `docker-down`

## Block 6.6 — Acceptance

- [ ] `specs/006-production-readiness/acceptance.md`
- [ ] All quality gates pass per package
- [ ] `docker compose up` produces a working stack from a clean checkout
- [ ] CI green on push

## Milestone gate

- [ ] Every §10 acceptance criterion verified in `acceptance.md`
- [ ] All docs from §9 exist
- [ ] No secrets in source control (grep check)
- [ ] Commit and push
