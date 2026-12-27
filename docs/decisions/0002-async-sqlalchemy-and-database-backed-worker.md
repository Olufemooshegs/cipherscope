# ADR 0002 — Async SQLAlchemy and a Database-Backed Worker

**Status:** Accepted
**Date:** 2026-12-12
**Context:** M3 (Backend Platform)

## Context

Two questions came up during M3:

1. **Synchronous or asynchronous database access?** The backend is FastAPI,
   which is async-native. Synchronous SQLAlchemy would either block the
   event loop or force every endpoint into a thread pool.
2. **How to run scans in the background?** Uploads produce work that takes
   seconds (extract, parse, assess). That work cannot happen inside the
   HTTP request. A queue is required.

For the queue, master spec §7.4 is explicit:

> Initially, use a database-backed job mechanism and a separate worker
> process. Redis and a dedicated message broker are not required for the
> first implementation.

## Decision

### Database access: async SQLAlchemy 2.x with `asyncpg`

- All models are declared with SQLAlchemy 2.x `Mapped[...]` style.
- The engine is created with `create_async_engine(settings.DATABASE_URL)`.
- Endpoints receive a session via a `get_db` dependency.
- Alembic migrations run through an async `env.py`.

### Worker: a separate Python process polling the `scans` table

- The backend inserts a `Scan` row with `status = pending` on upload.
- The worker (`app.workers.scanner_worker`) is a separate process started
  with `python -m app.workers.scanner_worker`.
- It claims work with:

  ```sql
  SELECT ... FROM scans
  WHERE status = 'pending'
  LIMIT 1
  FOR UPDATE SKIP LOCKED
  ```

The claim marks status = running and commits. Multiple workers can run
concurrently without double-claiming — Postgres's row-level lock with
SKIP LOCKED guarantees that.

After work finishes, the scan is marked completed or failed in one
transaction with the persisted findings and assessments.

When no pending scan is found, the worker sleeps 2 seconds and retries.

## Consequences

### Positive

Async SQLAlchemy fits FastAPI's execution model and matches the style of
the rest of the stack. No thread-pool mental overhead.

The worker needs no extra infrastructure. Only PostgreSQL is required,
which the backend already needs.

FOR UPDATE SKIP LOCKED is a well-known, battle-tested pattern for
database-backed job queues. It is what Sidekiq-style systems use under
the hood when backed by Postgres.

The worker is a plain Python process. It can be run in a container
(backend/Dockerfile.worker), as a systemd unit, or alongside the backend
in docker compose.

The state of every job is visible in the scans table. No hidden state
in a broker.

### Negative

Polling introduces latency. A newly uploaded scan may wait up to 2
seconds before being picked up. Acceptable for a scanning tool; would not
be acceptable for real-time job processing.

No built-in retry semantics. A failed scan stays failed until
someone re-uploads. Adding retry logic is future work.

Single-worker recommendation. The uploads_data volume is shared
between backend and worker. Running multiple workers is safe at the
database level (via SKIP LOCKED), but concurrent deletes on the shared
volume have not been tested. docs/operations.md documents one worker as
the MVP operating mode.

asyncpg requires greenlet. sqlalchemy[asyncio] must be
installed, not plain sqlalchemy. This is documented in
backend/pyproject.toml.

## Alternatives considered

### Synchronous SQLAlchemy + thread pool

Would simplify some code paths but reintroduce a thread-pool mental model
in an async framework. Rejected.

### Celery + Redis

Master spec §7.4 explicitly excludes this for the first implementation.
Additional infrastructure, additional failure modes, and the worker needs
to run somewhere anyway. Rejected for M3.

### `pg_notify + listen`

PostgreSQL's LISTEN/NOTIFY would eliminate the 2-second polling latency.
But it requires a persistent listener connection in the backend and careful
reconnection logic. Overkill for the current scale. A reasonable future
optimization. Deferred.

### In-process background tasks

BackgroundTasks in FastAPI would run the scan in the same process as the
HTTP server. Uploads would compete with API requests for CPU. Master spec
§6.3 requires benchmark and scan execution to be isolated from API
requests. Rejected.

## References

- `specs/000-master-spec/spec.md` §5.3, §6.3, §7.4, §10
- `specs/003-backend-platform/spec.md` §6
- `backend/app/workers/scanner_worker.py`
- `docs/operations.md` §4 (worker behavior, scaling)
