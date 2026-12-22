# Changelog

All notable changes to CipherScope are recorded here. The format is inspired
by [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
uses milestone-based versioning (M1, M2, ...) before adopting SemVer.

## [Unreleased] — Reliability remediation (R1)

Audit-driven fixes for the issues filed against M1–M6.

### Fixed

- **CSP-01** — ZIP directory entries no longer break extraction. Archives
  with explicit directory entries (macOS Compress, `zip -r`, GitHub
  download ZIPs) now extract successfully.
- **CSP-03 (partial)** — Extraction now enforces a cumulative
  decompressed-byte limit while streaming (not only the declared metadata
  size). Upload failure paths now clean up temporary artifacts on any
  exception, not just `HTTPException`.
- **CSP-02** — Worker lifecycle hardening: added `started_at`,
  `heartbeat_at`, `attempt_count`, `max_attempts`, `worker_id` columns to
  `scans`. Worker renews a heartbeat while processing. On each loop, stale
  scans (heartbeat older than 60 s) are reset to `pending` if attempts
  remain, or marked `failed` at max attempts. The missing-dir check is now
  inside the try/except that marks the scan failed.
- **CSP-05** — Benchmark P95 now uses the nearest-rank convention
  (`ceil(0.95 * n) - 1`), not `int(0.95 * n)` (which returned the max for
  n=20). X25519 category is now `key_agreement` (was `kem`) with an updated
  note explaining that its encaps/decaps mapping is not equivalent to
  ML-KEM's.
- **CSP-06** — `main` is now the repository default branch (was stale
  `master`); stale `master` branch deleted.
- **CSP-07** — `backend` and `worker` containers now run with
  `read_only: true`, tmpfs `/tmp` (shared uploads volume preserved),
  `cap_drop: [ALL]`, `no-new-privileges:true`, and
  `deploy.resources.limits` (CPU/memory/pids). Worker gets 2 GB + 256 pids,
  backend gets 1 GB + 256 pids.
- **CSP-08** — `/projects/{id}/scans` upload is rate-limited (10/min per
  client IP) and rejects new uploads when the user already has 5 active
  (pending or running) scans. Prevents queue flooding and disk exhaustion
  by an authenticated abuser.
- **CSP-09** — Test coverage for critical security and lifecycle behavior:
  archive extraction (6 tests including ZIP dir entries, path traversal,
  symlink rejection, oversize), worker lifecycle (7 tests for lease,
  heartbeat, stale-scan recovery, claim ordering), end-to-end
  upload→scan→assess→results, cross-user authorization (projects, scans,
  benchmark runs, reports all return 404 to a non-owner), upload cleanup
  on any failure path, frontend vitest setup (4 tests: API client token
  interceptor + auth page render), frontend lint+test wired into CI.

### Added

- **CSP-04** — M4/M5 application integration (previously deferred as
  standalone-package-only):
  - Backend: `benchmark_runs` table with full lease/heartbeat lifecycle
    (`started_at`, `heartbeat_at`, `attempt_count`, `max_attempts`,
    `worker_id`); 5 benchmark endpoints
    (`GET /benchmarks/algorithms`, `POST /benchmarks/runs`,
    `GET /benchmarks/runs`, `GET /benchmarks/runs/{id}`,
    `GET /benchmarks/runs/{id}/results`); worker claims and processes
    runs via `cipherscope_bench.benchmark.*`, persists environment +
    results as JSONB
  - Backend: `reports` table; JSON payload builder
    (`app/services/report_generator.py`); PDF rendering via `fpdf2`;
    4 report endpoints (`POST /projects/{id}/reports`,
    `GET /projects/{id}/reports`, `GET /reports/{id}`,
    `GET /reports/{id}/pdf`)
  - Frontend: `/dashboard/benchmarks` (list + create modal with algorithm
    picker, iterations, 3 s polling); `/dashboard/benchmarks/[id]`
    (environment metadata + results table); "Benchmarks" nav link on the
    dashboard header
  - Frontend: reports section on `/dashboard/projects/[id]` with
    "Generate Report" on completed scans + list of past reports;
    `/dashboard/reports/[id]` detail page with payload preview and PDF
    download
  - Tests: 6 benchmark API + worker tests, 5 report tests
  - Docs: R1.5 addendum on M4/M5 acceptance docs; new "R1.5 Addendum"
    section in `docs/architecture.md`
## [M6] — Production Readiness

### Added

- `backend/Dockerfile` (API image) and `backend/Dockerfile.worker`
  (worker image), both non-root (`app`, UID 1000), Python 3.12-slim base
- `apps/web/Dockerfile` (multi-stage Next.js build, Node 20-alpine),
  non-root `app` user
- `docker-compose.yml` full-stack: `db` (with `pg_isready` healthcheck),
  `backend` (with `HEALTHCHECK` on `/health/ready`), `worker`, and `web`
- Shared `uploads_data` volume between `backend` and `worker` at
  `/tmp/cipherscope_uploads`
- `.env.example` documenting all required runtime environment variables
- `.dockerignore` files at repo root and `apps/web/` to keep image build
  context small
- `GET /health/live` (process liveness) and `GET /health/ready`
  (PostgreSQL `SELECT 1`, 503 on failure)
- Structured JSON logging (`app/core/logging.py`) with `request_id`
  contextvar, `X-Request-ID` header middleware
- In-memory fixed-window rate limiter on `/auth/login` and
  `/auth/register` (5 requests/minute/client)
- `ENVIRONMENT` setting; production refuses to start with placeholder
  `SECRET_KEY`
- `FRONTEND_ORIGINS` setting drives CORS allowlist
- Password minimum length of 8 enforced on registration
- `.github/workflows/test.yml` — per-package CI jobs (scanner, assessment,
  bench, backend with PostgreSQL service, web build)
- `.github/workflows/security.yml` — dependency review on PRs, `pip-audit`
  and `npm audit` on push + weekly schedule, Trivy image scans on schedule
- `docs/deployment.md`, `docs/operations.md`, `docs/architecture.md`
- Three ADRs: `docs/decisions/0001-monorepo-layout.md`,
  `0002-async-sqlalchemy-and-database-backed-worker.md`,
  `0003-openssl-over-liboqs-for-benchmarks.md`
- `backend/README.md`
- `specs/006-production-readiness/` — spec, plan, tasks, acceptance

### Changed

- Backend replaced `python-jose` with `PyJWT` (fixes unfixed HS256
  token-forgery advisory in `python-jose`)
- `backend/Dockerfile` `HEALTHCHECK` now targets `/health/ready`
- Root README status table updated: M1–M6 all marked Complete
- Root README gets a "Quick start" covering the full stack

### Security

- `PYSEC-2026-1325` (`ecdsa` side-channel) is explicitly ignored in
  `pip-audit` — `0.19.2` is the latest release and the advisory has no
  upstream fix
- Non-root containers, fail-fast on default `SECRET_KEY` in production,
  CORS restricted by setting, password minimum length, auth rate limiting

### Known limitations

- Rate limiter is in-memory and single-instance
- One worker instance recommended (shared uploads volume not designed for
  parallel deletes)
- No Prometheus exporter (metrics documented as SQL queries and access
  logs)
- No scheduled database backups (procedure documented, must be wired by
  the operator)
- `docker compose down -v` wipes the database volume

## [M5] — Frontend Platform

### Added

- Next.js 15 App Router app under `apps/web/` (TypeScript, Tailwind)
- `/` — register and login screen with brand-consistent dark UI
- `/dashboard` — project list, create project modal, ZIP upload
- `/dashboard/projects/[id]` — scan history with auto-refresh (3s)
- `/dashboard/scans/[id]` — findings + assessments view with priority
  badges and NIST recommendation excerpts
- `src/lib/api.ts` — Axios client with JWT interceptor
- `NEXT_PUBLIC_API_URL` env var support (default
  `http://127.0.0.1:8000`)
- `specs/005-frontend-platform/acceptance.md`
- `apps/web/README.md` (custom, replaces Next.js template)

### Changed

- CORS on the backend now allows `http://localhost:3000` and
  `http://127.0.0.1:3000`
- Dynamic route pages wrapped in `<Suspense>` for Next.js 15 App Router
  compatibility with `useParams()`

## [M4] — Benchmark Engine

### Added

- `packages/crypto_bench` independent package + `cipherscope-bench` CLI
- KEM benchmarks: X25519 (classical baseline), ML-KEM-768, ML-KEM-1024
- Signature benchmarks: RSA-2048, ECDSA P-256, ML-DSA-44, ML-DSA-65,
  ML-DSA-87
- Metrics: key generation, sign/verify, encaps/decaps latency; mean,
  median, p95; public key, private key, signature, ciphertext sizes
- Environment metadata (platform, Python, CPU count, `cryptography`
  version, OpenSSL version)
- `specs/004-benchmark-engine/` — spec, acceptance

### Notes

- `liboqs` was evaluated and rejected — see
  `docs/decisions/0003-openssl-over-liboqs-for-benchmarks.md`
- OpenSSL 3.5+ (via `cryptography`) provides ML-KEM and ML-DSA natively
- SLH-DSA is not benchmarked — not exposed by `cryptography` at the time
  of release

## [M3] — Backend Platform

### Added

- FastAPI application under `backend/` with async SQLAlchemy 2.x and
  Alembic migrations
- JWT authentication (HS256), bcrypt password hashing
- `/auth/register`, `/auth/login`, `/auth/me`
- `/projects` CRUD, `/projects/{id}/scans` upload + list
- `/scans/{id}`, `/scans/{id}/results`
- Safe ZIP extraction (`app/services/archive.py`): size cap, file-count
  cap, path traversal protection, symlink rejection
- Database-backed worker (`app/workers/scanner_worker.py`) using
  `SELECT ... FOR UPDATE SKIP LOCKED`
- PostgreSQL schema: `users`, `projects`, `scans`, `findings`,
  `assessments`
- `specs/003-backend-platform/` — spec, acceptance

### Integration

- Worker calls `cipherscope_scanner.Scanner` on the extracted upload
  directory and `cipherscope_assessment.Assessor` on the findings
- Findings and assessments are persisted in one transaction with the scan
  status update

## [M2] — PQC Assessment Engine

### Added

- `packages/assessment` independent package
- `Assessor.assess(finding)` returns a single `Assessment`
- Classification taxonomy: `quantum_vulnerable`, `quantum_weakened`,
  `classically_broken`, `quantum_resistant`, `unknown`
- Priority matrix keyed on `(classification, operation, finding_confidence)`
- Limitation codes: `runtime_operation_not_established`,
  `data_lifetime_unknown`, `exposure_unknown`, `scanner_confidence_low`,
  `algorithm_granularity_coarse`
- NIST recommendation mapping — ML-KEM (FIPS 203), ML-DSA (FIPS 204),
  SLH-DSA (FIPS 205)
- KEM/signature boundary enforced at three layers: model validator, rule
  generation, acceptance tests
- `specs/002-pqc-assessment/` — spec, plan, tasks, acceptance
- `docs/assessment-methodology.md`

### Hard rules encoded

- ML-KEM is never recommended for signature operations
- ML-DSA and SLH-DSA are never recommended for key establishment
- HMAC is never classified as an asymmetric mechanism
- Missing information is recorded as a limitation code, not guessed at

## [M1] — Cryptographic Scanner Engine

### Added

- `packages/scanner` independent package + `cipherscope-scan` CLI
- Contract v1.0: `Finding`, `ScannerResult`, deterministic sort, versioned
  schema
- File discovery with documented limits (max files, max bytes, binary
  sniffing, symlink skip, dependency directory skip)
- **Python AST analyzer** (`detection_method=ast`) with import-alias
  resolution
- **JavaScript/TypeScript analyzer** (`detection_method=syntax_parse`)
  using tree-sitter
- **Structured config analyzers** for JSON/YAML/TOML
  (`detection_method=config_parse`) with context-aware key matching
- **Text-rule analyzers** for nginx, OpenSSL, SSH, Dockerfile
- Rules:
  - Python: `PY-RSA-001`, `PY-ECC-001`, `PY-ED25519-001`, `PY-AES-001`,
    `PY-CHACHA-001`, `PY-HMAC-001`, `PY-HASH-001/002/003`,
    `PY-JWT-001`
  - JS/TS: `JS-RSA-001`, `JS-ECC-001`, `JS-EDDSA-001`, `JS-AES-001`,
    `JS-HMAC-001`, `JS-HASH-001/002/003`, `JS-JWT-001`
  - Config: `CFG-TLS-001`, `CFG-TLS-002`, `CFG-OPENSSL-001`,
    `CFG-SSH-001`, `DF-TLS-001`
- Evidence sanitizer — mandatory redaction of PEM keys, certificates,
  passwords, tokens, AWS credentials, Bearer tokens
- `specs/001-scanner-engine/` — spec, plan, tasks, acceptance
- `docs/scanner-rules.md`

### Security posture

- No execution, import, or evaluation of scanned files
- No outbound network access during scan
- Binary and oversized files filtered at discovery
- Evidence sanitized before storage or output

## [Initial] — Repository bootstrap

### Added

- `README.md`, `LICENSE` (MIT), `SECURITY.md`, `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1)
- Root `specs/000-master-spec/spec.md` — master product specification
- `Makefile`, `.gitignore`, `.pre-commit-config.yaml`
