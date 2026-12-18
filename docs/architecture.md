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
