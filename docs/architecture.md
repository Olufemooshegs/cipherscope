# CipherScope Architecture

One-page overview of the system: what each milestone delivers, how the pieces
talk to each other, and where the boundaries are.

## The pipeline
Discover -> Understand -> Assess -> Benchmark -> Plan -> Report

text

| Stage | Milestone | Package / service |
|---|---|---|
| Discover | M1 | `packages/scanner` |
| Assess | M2 | `packages/assessment` |
| Backend | M3 | `backend` (API + worker + Postgres) |
| Benchmark | M4 | `packages/crypto_bench` |
| Frontend | M5 | `apps/web` |
| Production | M6 | Dockerfiles, CI, docs |

## Component diagram
+-------------------------+
| apps/web (Next.js) |
| - auth, projects |
| - ZIP upload |
| - findings view |
+------------+------------+
| HTTP + JWT
v
+-------------------------+
| backend (FastAPI) |
| - /auth /projects |
| - /scans + upload |
| - worker job queue |
+-----+-------------+-----+
| |
writes | | reads/writes
v v
+-------------------------+
| PostgreSQL |
| users, projects, |
| scans, findings, |
| assessments |
+------------+------------+
^
| SELECT FOR UPDATE SKIP LOCKED
|
+------------+------------+
| worker |
| app.workers. |
| scanner_worker |
+-----+-------------+-----+
| |
imports | | imports
v v
+--------------+ +--------------+
| cipherscope | | cipherscope |
| _scanner | | _assessment |
| (M1) | | (M2) |
+--------------+ +--------------+

Standalone (no backend dependency):

+-------------------------+
| crypto_bench (M4) |
| cipherscope-bench CLI |
| OpenSSL via cryptography|
+-------------------------+

text

## Packages and boundaries

### `packages/scanner` (M1)

- **Input:** a directory of source/config files
- **Output:** `ScannerResult` — a versioned JSON contract with normalized
  `Finding` records
- **No dependencies** on FastAPI, SQLAlchemy, or any M3+ component
- **Independently installable:** `pip install -e packages/scanner`
- **Detection methods:** `ast` (Python), `syntax_parse` (tree-sitter for
  JS/TS), `config_parse` (JSON/YAML/TOML), `text_rule` (nginx, OpenSSL, SSH,
  Dockerfile)
- **Hard rule:** parsed as data only, never executed

### `packages/assessment` (M2)

- **Input:** `Finding` objects from M1
- **Output:** `Assessment` records — classification, priority, confidence,
  limitation codes, recommendations, references
- **Only coupling to M1:** `from cipherscope_scanner.models import Finding`
- **Rule tables, not scoring:** classification and priority are lookup tables
  keyed on `(family, algorithm)` and `(classification, operation,
  finding_confidence)`
- **KEM / signature boundary** is enforced at three layers — model
  validator, rule generation, and acceptance tests

### `backend` (M3)

- FastAPI application, async SQLAlchemy 2.x, Alembic migrations
- Auth: JWT (HS256), bcrypt password hashing, in-memory rate limiter on
  auth routes
- Uploads: size cap, extension check, safe ZIP extraction (`safe_extract`)
- Worker: DB-backed job queue using `SELECT ... FOR UPDATE SKIP LOCKED`
- **Does not reimplement M1 or M2** — imports both packages

### `packages/crypto_bench` (M4)

- Independently usable CLI (`cipherscope-bench`)
- Uses `cryptography` (bundled OpenSSL) for both classical and post-quantum
  algorithms
- No `liboqs` dependency — OpenSSL 3.5+ provides ML-KEM and ML-DSA natively
- Records environment metadata with every result

### `apps/web` (M5)

- Next.js App Router + TypeScript + Tailwind
- Auth token in `localStorage`; all authorization enforced on the backend
- Pages: `/` (auth), `/dashboard`, `/dashboard/projects/[id]`,
  `/dashboard/scans/[id]`

## Data flow: a scan

1. User uploads a ZIP through the frontend
2. Backend validates and extracts it to `/tmp/cipherscope_uploads/{scan_id}/`
   (shared volume with the worker)
3. Backend creates a `Scan` row with `status = pending`
4. Worker claims the scan (`pending -> running`)
5. Worker calls `Scanner.scan_path(...)` (M1)
6. Worker calls `Assessor.assess_many(findings)` (M2)
7. Worker persists `Finding` and `Assessment` rows in one transaction
8. Worker marks the scan `completed` and deletes the temp directory
9. Frontend polls `/scans/{id}/results` and renders findings + assessments

## Database schema (PostgreSQL)
users (id, email, hashed_password, is_active, created_at)
|
+-- projects (id, owner_id, name, description, created_at, updated_at)
|
+-- scans (id, project_id, status, scanner_version,
| assessor_version, error_message,
| created_at, completed_at)
| |
| +-- findings (id, scan_id, rule_id, algorithm,
| | algorithm_family, operation, file_path,
| | line_number, language, confidence, evidence)
| | |
| | +-- assessments (id, finding_id, classification,
| | priority, confidence, explanation,
| | limitations jsonb, recommendations jsonb)

text

Cascading deletes: deleting a user deletes their projects; deleting a project
deletes its scans; deleting a scan deletes its findings; deleting a finding
deletes its assessment.

## Contract stability

- **M1 output schema** (`schema_version = "1.0"`) is consumed by M2 and M3.
  Changing it requires a schema version bump and coordinated update.
- **M2 output schema** (`schema_version = "1.0"`) is persisted as JSONB in
  `assessments.recommendations` and rendered by M5.
- **M1/M2 packages are imported, not duplicated.** Backend and worker both
  use the same code paths as the standalone packages.

## Security posture

- Uploaded content is untrusted. ZIP extraction is bounds-checked (size,
  count, path traversal, symlinks) before analysis.
- Python analyzer uses `ast.parse`; JS/TS uses tree-sitter; config files use
  their standard parsers. **No scanned file is executed or imported.**
- Evidence strings are sanitized: PEM blocks, passwords, tokens, AWS
  credentials are redacted before storage.
- Containers run as non-root (UID 1000, `app` user).
- Secrets come from `.env` via `pydantic-settings`; production startup
  refuses a placeholder `SECRET_KEY`.
- CORS origins are configured from `FRONTEND_ORIGINS`.

## What is deliberately out of scope

Master spec §15 lists the roadmap. For M6 specifically, the excluded items
are Kubernetes manifests, cloud-provider deployment guides, Prometheus /
Grafana, distributed rate limiting, and enterprise SSO. See
`specs/006-production-readiness/spec.md` §11.

---

## R1.5 Addendum — Benchmarks and Reports Integration

R1.5 wired the M4 benchmark engine and the M5 report interface into the
application. This addendum records what was added to the architecture.

### New top-level resources

| Resource | Owner | Lifecycle |
|---|---|---|
| `benchmark_runs` | `users` (via `owner_id`) | Same lease/heartbeat pattern as `scans`: `pending → running → completed / failed`, with `attempt_count`, `max_attempts`, `worker_id`, `heartbeat_at` |
| `reports` | `projects` + `scans` (via `project_id`, `scan_id`) | Generated on demand from a completed scan; immutable payload JSONB |

### Schema additions
benchmark_runs (id, owner_id, status, iterations, algorithms jsonb,
environment jsonb, results jsonb, error_message,
created_at, started_at, completed_at,
heartbeat_at, attempt_count, max_attempts, worker_id)
| FK owner_id -> users.id (cascade on delete)

reports (id, project_id, scan_id, report_type, payload jsonb,
created_at, created_by)
| FK project_id -> projects.id (cascade on delete)
| FK scan_id -> scans.id (cascade on delete)
| FK created_by -> users.id (set null on delete)

text

### Worker loop (updated)

The single worker loop drains two queues in order:

1. `scans` (existing M1+M2 pipeline)
2. `benchmark_runs` (M4 package via `cipherscope_bench.benchmark.*`)

Both use the same `SELECT ... FOR UPDATE SKIP LOCKED` claim with heartbeat
renewal and stale-run recovery (`recover_stale_scans`,
`recover_stale_benchmark_runs`). Scans are claimed first; if none are
pending the worker checks benchmark runs; if neither exists it sleeps for
2 s.

### Benchmark flow

1. User opens `/dashboard/benchmarks` and clicks **New run**
2. Frontend calls `GET /benchmarks/algorithms` (catalog; PQ entries
   filtered by `pq_available()` in the running backend)
3. Frontend calls `POST /benchmarks/runs` with iterations + optional
   algorithm list → `202 Accepted` with a `pending` run
4. Worker claims the run, sets `running`, calls `cipherscope_bench` for
   each requested algorithm, stores `environment` + `results` JSONB,
   marks `completed`
5. Frontend polls `GET /benchmarks/runs/{id}` every 3 s until status is
   `completed` (or `failed`), then renders the results table

### Report flow

1. Project page lists scans; each completed scan gets a **Generate Report**
   button
2. `POST /projects/{id}/reports` (with `scan_id` or omitted → latest
   completed scan) builds the JSON payload from the scan's findings,
   assessments, and recommendation data, and persists it as a `reports`
   row
3. Report detail page `/dashboard/reports/{id}` renders the payload
   (summary, findings, methodology + limitations)
4. **Download PDF** hits `GET /reports/{id}/pdf` → `fpdf2` renders the same
   payload → returned as `application/pdf` with
   `Content-Disposition: attachment`

### API additions (all under `/api/v1`)

| Method | Path | Notes |
|---|---|---|
| GET  | `/benchmarks/algorithms`         | Static catalog; PQ filtered |
| POST | `/benchmarks/runs`               | 202 Accepted; rate-limited 5/min |
| GET  | `/benchmarks/runs`               | Own runs, last 50 |
| GET  | `/benchmarks/runs/{id}`          | Detail |
| GET  | `/benchmarks/runs/{id}/results`  | Results-only view |
| POST | `/projects/{id}/reports`         | 201 Created |
| GET  | `/projects/{id}/reports`         | Summaries (no payload) |
| GET  | `/reports/{id}`                  | Full payload |
| GET  | `/reports/{id}/pdf`              | PDF download |

All routes are owner-scoped; cross-user access returns 404.

### Contract stability — what changed

- `benchmark_runs.results` — list of `BenchmarkResult` objects (same shape
  as `packages/crypto_bench` output).
- `reports.payload` — `schema_version: "1.0"` JSON with `project`, `scan`,
  `findings` (list of `{finding, assessment}` pairs), `benchmarks` (empty
  in per-scan reports), and `methodology` (scanner/assessor versions +
  notes + limitations).

Neither the M1 `Finding` contract nor the M2 `Assessment` contract
changed.