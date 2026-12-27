# Operations Guide

Day-two operational reference for a running CipherScope deployment: logs,
health endpoints, backups, worker behavior, and troubleshooting.

## 1. Service layout

| Service | Container | Port (host) | Notes |
|---|---|---|---|
| `db` | `cipherscope-db-1` | `15432` | PostgreSQL 15 |
| `backend` | `cipherscope-backend-1` | `8000` | FastAPI, runs migrations manually |
| `worker` | `cipherscope-worker-1` | — | Polls `scans` table for pending jobs |
| `web` | `cipherscope-web-1` | `3000` | Next.js |

All four are managed with `docker compose`.

## 2. Health endpoints

| Endpoint | Purpose | Returns |
|---|---|---|
| `GET /health` | General health, includes a `SELECT 1` | `200 {"status":"ok"}` or `503` |
| `GET /health/live` | Process liveness — no DB | `200 {"status":"ok"}` |
| `GET /health/ready` | Readiness — DB `SELECT 1` | `200 {"status":"ok"}` or `503` |

The Docker `HEALTHCHECK` on the `backend` image hits `/health/ready`. Use
`/health/live` if you later add a process manager or orchestrator that wants
a probe that does not fail during a database outage.

From the host:

```bash
curl -s http://localhost:8000/health/ready
```

## 3. Logs

The backend and worker emit one JSON object per line:

```json
{"timestamp": "2026-12-17T21:15:00+00:00", "level": "INFO",
 "logger": "uvicorn.access", "message": "GET /health 200", "request_id": "-"}
```

Fields:

- `timestamp` — UTC ISO-8601
- `level` — `DEBUG`, `INFO`, `WARNING`, `ERROR`
- `logger` — Python logger name
- `message` — log message
- `request_id` — from the `X-Request-ID` header if the client sent one,
  otherwise a generated UUID for that request

Tail a service:

```bash
docker compose logs backend --tail 50
docker compose logs worker  --tail 50
```

Follow live:

```bash
docker compose logs -f backend
```

## What is never logged

- Uploaded source code
- Finding evidence strings that could contain secrets
- Passwords or JWT tokens
- Environment variables (including `SECRET_KEY`, `POSTGRES_PASSWORD`)

The scanner's evidence sanitizer is applied before a finding is stored. Log
lines only describe requests, counts, and status transitions.

## 4. Background worker

The worker process is a single loop that:

- Claims a pending scan row with `SELECT ... FOR UPDATE SKIP LOCKED`
- Marks it running
- Calls `cipherscope_scanner.Scanner` on the extracted upload directory
- Calls `cipherscope_assessment.Assessor` on the findings
- Persists `Finding` and `Assessment` rows in one transaction
- Marks the scan completed
- Deletes the temporary extraction directory

If the scan raises, the worker sets status = failed, records
error_message, and cleans up the temp directory. The loop continues.

### Scaling

SELECT ... FOR UPDATE SKIP LOCKED makes it safe to run multiple worker
instances against the same database, but the upload staging directory is a
shared volume (uploads_data). For MVP, run one worker. If you scale to
more workers, ensure the shared volume can handle concurrent deletes across
containers — the current code tolerates it, but tests have not exercised
concurrent workers.

### Polling interval

The worker sleeps 2 seconds when no pending scan is found. There is no
push-based notification; uploads wait up to ~2 seconds before being picked up.

## 5. Backup and recovery

### Database backup

```bash
docker exec cipherscope-db-1 pg_dump -U cipherscope cipherscope > backup.sql
```

Schedule this with cron or your platform's scheduled-job mechanism. A
reasonable cadence is hourly for production, weekly for smaller deployments.

### Database restore

Stop the stack, restore into a fresh database volume, start again:

```bash
docker compose down
docker compose up -d db
sleep 5
docker exec -i cipherscope-db-1 psql -U cipherscope cipherscope < backup.sql
docker compose up -d
```

The alembic_version table is included in the dump, so the restored database
is already at the migration version of the backup.

### Uploaded archives

Uploaded ZIPs and their extracted contents are not retained after scan
completion. The worker deletes both the extracted directory and the source
ZIP. There is nothing to back up for uploads.

### Findings and assessments

Stored in PostgreSQL — covered by the database backup above.

### Recovery objectives (documented, not measured)

- **RPO** — the age of the most recent database dump
- **RTO** — the time to restore the dump plus restart the stack

Neither has been measured on your hardware. Treat them as planning
statements, not SLOs.

## 6. Common failures

### `password authentication failed for user "cipherscope"`

The Postgres volume exists with a different password than .env.

Either reset .env to match the stored password, or wipe the volume with
docker compose down -v and re-run migrations. See
docs/deployment.md §6 for password rotation without wiping.

### `relation "users" does not exist`

Migrations have not run on the current database volume:

```bash
docker compose run --rm backend alembic upgrade head
```

### Backend starts, `/health/ready` returns 503

The API process is up but cannot reach the database. Check:

```bash
docker compose ps
docker compose logs db --tail 20
```

The db service must show (healthy).

### Worker is up but scans stay pending

Check worker logs:

```bash
docker compose logs worker --tail 20
```

Common causes:

- DATABASE_URL in the worker env does not match the db service

- Migration was not run, so scans table does not exist

- The uploads_data volume is not mounted, so backend and worker see
  different /tmp/cipherscope_uploads directories — the worker cannot find
  the extracted directory and marks the scan failed with Missing extracted directory

### `SECRET_KEY` must not be a placeholder value

The backend refuses to start in ENVIRONMENT=production when SECRET_KEY
is still one of the documented placeholder strings. Generate a real value:

```bash
openssl rand -hex 32
```

Put it in .env and restart backend and worker.

### Rate limiter returns 429 for legitimate users

The in-memory rate limiter allows 5 requests per minute per client IP on
/auth/login and /auth/register. Behind a proxy, all requests may share
one source IP. For production behind a reverse proxy, either:

- Set ENVIRONMENT=production and accept the limit as a defense against
  password guessing, or

- Replace the in-memory limiter with a Redis-backed one (out of scope for
  M6, listed in specs/006-production-readiness/spec.md §11)

### `docker compose up` fails with "port already allocated"

db maps host port 15432 to avoid conflicts with a system Postgres on
5432. If 15432 is also taken, edit docker-compose.yml to another free
port.

## 7. Metrics

No Prometheus exporter is wired in for M6. The following signals are
available today:

| Signal | Where |
|---|---|
| Scan count by status | `SELECT status, COUNT(*) FROM scans GROUP BY status;` |
| Scan duration | `completed_at - created_at` per scan row |
| Worker poll interval | Hardcoded 2s in `app.workers.scanner_worker` |
| API request count | Parsed from `uvicorn.access` JSON logs |

Formal Prometheus instrumentation is listed as a roadmap item in
specs/006-production-readiness/spec.md §11.

## 8. Dependency and image security

The Security GitHub Actions workflow runs:

- Dependency review on pull requests
- `pip-audit` for all Python packages on every push and weekly
- `npm audit` for the frontend on every push and weekly
- Trivy image scans on the weekly schedule

PYSEC-2026-1325 (ecdsa) is explicitly ignored in the workflow because
0.19.2 is the latest release and the advisory has no upstream fix.

To add a new ignore, edit .github/workflows/security.yml and document the
reason in a comment next to the flag.

## 9. Known limitations

Carried from specs/006-production-readiness/spec.md §11:

- Rate limiting is in-memory and single-instance

- No automatic backup scheduling (documented here, must be wired by the operator)

- No Prometheus/Grafana

Single worker recommended

No distributed lock on the uploads volume for multi-worker setups
