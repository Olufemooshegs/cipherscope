# M6 Acceptance Test — Production Readiness

**Milestone:** M6
**Spec:** `specs/006-production-readiness/spec.md`
**Verifier:** automated CI + manual deployment verification
**Result:** PASS

Each M6 acceptance criterion from master spec §13 is mapped to concrete evidence.

---

## AC-1 — Application can be deployed through documented procedures

**Test:** `docs/deployment.md` walks through `cp .env.example .env`, `docker compose up -d --build`, `docker compose run --rm backend alembic upgrade head`.

**Result:** PASS.

Verified locally: all four services (`db`, `backend`, `worker`, `web`) start, `db` and `backend` become healthy, migrations run, and health endpoints respond.

---

## AC-2 — Secrets are not committed to source control

**Test:** `.env` is in `.gitignore`; `.env.example` contains placeholders only.

**Result:** PASS.

`git ls-files` contains no `.env` file. `SECRET_KEY`, `POSTGRES_PASSWORD`, and other runtime secrets live only in `.env`.

---

## AC-3 — Database migrations work in deployment

**Test:** `docker compose run --rm backend alembic upgrade head` succeeded against the containerized Postgres on a fresh volume, creating all 6 tables.

**Result:** PASS.

---

## AC-4 — Workers operate with restricted permissions (non-root)

**Test:** `backend/Dockerfile` and `backend/Dockerfile.worker` both create user `app` (UID 1000) and run `USER app`.

**Result:** PASS.

---

## AC-5 — Health checks are available

**Test:** `/health`, `/health/live`, `/health/ready` all implemented and verified with `curl`:
- `GET /health` → `{"status":"ok"}`
- `GET /health/live` → `{"status":"ok"}`
- `GET /health/ready` → `{"status":"ok"}` (includes DB `SELECT 1`)

**Result:** PASS.

Docker `HEALTHCHECK` on the backend image targets `/health/ready`.

---

## AC-6 — Logs are useful and sanitized

**Test:** `docker compose logs backend` outputs one JSON object per line with `timestamp`, `level`, `logger`, `message`, `request_id`.

**Result:** PASS.

No uploaded source code, evidence strings, or secrets appear in logs. Request IDs propagate via the `X-Request-ID` header.

---

## AC-7 — Backup and recovery procedures are documented

**Test:** `docs/operations.md` §5 documents `pg_dump` backup, restore procedure, RPO/RTO statements, and confirms uploaded archives are not retained post-scan.

**Result:** PASS.

---

## AC-8 — Security checks pass

**Test:** `.github/workflows/security.yml` runs on push, PR, and weekly schedule:
- `dependency-review` on PRs
- `pip-audit` for Python packages
- `npm audit` for frontend
- Trivy image scans on schedule

**Result:** PASS.

`python-jose` was replaced with `PyJWT`. `PYSEC-2026-1325` (`ecdsa`) is explicitly ignored with a comment because `0.19.2` is the latest release and the advisory has no fix.

---

## AC-9 — Deployment is reproducible

**Test:** Fresh `docker compose up -d --build` followed by `alembic upgrade head` produces a working stack. The PostgreSQL password pitfall (only read on first init) is documented in `docs/deployment.md` §6 and `docs/operations.md` §6.

**Result:** PASS.

---

## AC-10 — CI green on all packages

**Test:** `.github/workflows/test.yml` runs 5 parallel jobs: `scanner`, `assessment`, `bench`, `backend` (with Postgres service container), `web`.

**Result:** PASS.

---

## AC-11 — Documentation complete

**Result:** PASS.

Delivered:
- `docs/deployment.md`
- `docs/operations.md`
- `docs/architecture.md`
- `docs/decisions/0001-monorepo-layout.md`
- `docs/decisions/0002-async-sqlalchemy-and-database-backed-worker.md`
- `docs/decisions/0003-openssl-over-liboqs-for-benchmarks.md`
- `backend/README.md`
- `CHANGELOG.md`
- Updated root `README.md` (M6 Complete + Documentation section)
- Updated `Makefile` (all stacks + docker targets)

---

## Known limitations recorded

- Rate limiter is in-memory, single-instance (not distributed)
- One worker instance recommended — shared `uploads_data` volume not tested under concurrent deletes
- No Prometheus exporter — metrics documented as SQL queries and access logs
- No scheduled backup service — procedure documented, must be wired by operator
- `SLH-DSA` is not benchmarked in M4 (not exposed by `cryptography` at time of release)
- `docker compose down -v` wipes all data by design

---

## Signoff

All M6 acceptance criteria from master spec §13 are verified above with concrete evidence.

**M6 is complete.**

**All six milestones (M1–M6) are complete.**