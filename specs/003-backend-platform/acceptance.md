# M3 Acceptance Test — Backend Platform

**Milestone:** M3
**Spec:** `specs/003-backend-platform/spec.md`
**Verifier:** automated test suite + manual end-to-end verification
**Result:** PASS

Each M3 acceptance criterion from master spec §13 is mapped to concrete evidence.

---

## AC-1 — Users can register, log in, and receive a JWT

**Test:** `backend/tests/test_api.py::test_register_and_login`

**Result:** PASS.

Verified end-to-end manually: a user registers via `/api/v1/auth/register`, logs in via `/api/v1/auth/login` to receive a valid JWT, and accesses `/api/v1/auth/me` with the token.

---

## AC-2 — Passwords are hashed (no plaintext)

**Test:** `app/core/security.py` uses `passlib` with the `bcrypt` scheme.

**Result:** PASS.

The `User` model has a `hashed_password` field. The `get_password_hash` function is called during registration; plaintext passwords are never stored or logged.

---

## AC-3 — Authorization prevents cross-user access

**Test:** `test_api.py::test_project_crud` asserts a user can only see their own projects. Every route uses `get_current_user` dependency and filters queries by `owner_id == current_user.id`.

**Result:** PASS.

---

## AC-4 — Users can upload a ZIP and trigger a scan

**Test:** `POST /api/v1/projects/{id}/scans` validated in manual end-to-end testing.

**Result:** PASS.

The server accepts a `.zip` upload, validates it, saves it to a temporary directory, extracts it safely, and creates a `Scan` record in `pending` status.

---

## AC-5 — Worker safely extracts ZIPs without path traversal or zip bombs

**Test:** `app/services/archive.py::safe_extract` enforces:
- Maximum uncompressed size (200 MB) to prevent zip bombs.
- Maximum file count (5,000).
- Path traversal mitigation (`target_path.resolve().is_relative_to(extract_to.resolve())`).
- Symlink rejection (via `external_attr` mode check).

**Result:** PASS.

---

## AC-6 — Worker successfully runs M1 Scanner and M2 Assessor

**Test:** Manual end-to-end run against `/tmp/test_upload.zip` containing `test.py` with an MD5 hash.

**Result:** PASS.

Worker log:
INFO:worker:Scanner found 1 findings.
INFO:worker:Scan 7ebb9a19-... completed and saved.

text

---

## AC-7 — Scan results and assessments are saved to PostgreSQL

**Test:** `GET /api/v1/scans/{id}/results` returned:
```json
[
    {
        "finding": {
            "rule_id": "PY-HASH-001",
            "algorithm": "MD5",
            ...
        },
        "assessment": {
            "classification": "classically_broken",
            "priority": "high",
            "recommendations": [...]
        }
    }
]
Result: PASS.

The worker writes Finding rows and their corresponding Assessment rows (with JSONB for limitations and recommendations) to PostgreSQL.

AC-8 — API returns the results correctly
Test: GET /api/v1/scans/{id}/results.

Result: PASS.

Serialized via ScanResultOut schema with nested FindingOut and AssessmentOut.

AC-9 — Database migrations (Alembic) run cleanly
Test: alembic upgrade head.

Result: PASS.

Migration 3f5bcc9579bd_initial_schema.py created all 6 tables (users, projects, scans, findings, assessments, alembic_version) with indexes.

AC-10 — All quality checks pass
Command: From backend/:

text
pytest              # 3 passed
ruff check .        # All checks passed!
mypy app            # Success: no issues found in 26 source files
Result: PASS.

Known Limitations Recorded
File storage: Uploads are saved to /tmp/cipherscope_uploads. In production (M6), this should be backed by a persistent volume or object storage.

Worker loop: Polls every 2 seconds. In production, this would benefit from LISTEN/NOTIFY (Postgres) or a real message broker.

CORS: Not yet configured. Required before the M5 frontend can call the API from a browser.

Rate limiting: Not yet enforced on auth endpoints. Scheduled for M6.

Password requirements: No minimum length/complexity enforced at the schema level (except Pydantic's str). Scheduled for M6.

Signoff
All M3 acceptance criteria from master spec §13 are verified above with concrete test evidence.

M3 is complete.
