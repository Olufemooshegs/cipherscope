# M3 — Backend Platform Specification

**Status:** Draft
**Depends on:** `specs/000-master-spec/spec.md`, `specs/001-scanner-engine/spec.md`, `specs/002-pqc-assessment/spec.md`
**Package:** `backend` (FastAPI application)

## 1. Objective

Build the central web API and background processing infrastructure. M3 turns the independent M1 and M2 packages into a persistent, multi-user application with secure authentication, project management, archive uploads, and asynchronous scan orchestration.

## 2. Tech Stack

- **Web Framework:** FastAPI (Python 3.11+)
- **Database ORM:** SQLAlchemy 2.x (async)
- **Database Migrations:** Alembic
- **Database:** PostgreSQL (required for JSONB support and concurrency)
- **Task Queue:** Database-backed worker (initially). No Redis/Celery yet.
- **Authentication:** JWT (JSON Web Tokens) with OAuth2 Password Flow.
- **Password Hashing:** Argon2 or Bcrypt.
- **File Uploads:** `python-multipart`

## 3. Database Schema (Entities)

### 3.1 User
- `id` (UUID, PK)
- `email` (String, Unique, Index)
- `password_hash` (String)
- `is_active` (Boolean)
- `created_at` (DateTime UTC)

### 3.2 Project
- `id` (UUID, PK)
- `owner_id` (UUID, FK -> User)
- `name` (String)
- `description` (Text, Nullable)
- `created_at` (DateTime UTC)
- `updated_at` (DateTime UTC)

### 3.3 Scan
- `id` (UUID, PK)
- `project_id` (UUID, FK -> Project)
- `status` (Enum: `pending`, `running`, `completed`, `failed`)
- `scanner_version` (String)
- `assessor_version` (String)
- `error_message` (Text, Nullable)
- `created_at` (DateTime UTC)
- `completed_at` (DateTime UTC, Nullable)

### 3.4 Finding (Persistence of M1 Output)
- `id` (UUID, PK)
- `scan_id` (UUID, FK -> Scan)
- `rule_id` (String, Index)
- `algorithm` (String)
- `algorithm_family` (String)
- `operation` (String)
- `file_path` (String)
- `line_number` (Integer)
- `language` (String)
- `confidence` (String)
- `evidence` (Text)

### 3.5 Assessment (Persistence of M2 Output)
- `id` (UUID, PK)
- `finding_id` (UUID, FK -> Finding, Unique)
- `classification` (String)
- `priority` (String)
- `confidence` (String)
- `explanation` (Text)
- `limitations` (JSONB)
- `recommendations` (JSONB)

## 4. API Endpoints (v1)

All endpoints are prefixed with `/api/v1`.

### 4.1 Authentication
- `POST /auth/register` - Create user.
- `POST /auth/login` - Returns JWT access token.
- `GET /auth/me` - Returns current user profile.

### 4.2 Projects (Protected)
- `POST /projects` - Create a project.
- `GET /projects` - List user's projects.
- `GET /projects/{id}` - Get project details.
- `DELETE /projects/{id}` - Delete project and cascade to scans/findings.

### 4.3 Scans & Uploads (Protected)
- `POST /projects/{id}/scans` - Accepts a `.zip` file upload, creates a `pending` scan record, and queues a background job.
- `GET /projects/{id}/scans` - List scans for a project.
- `GET /scans/{id}` - Get scan status and summary.
- `GET /scans/{id}/results` - Get full list of Findings and their Assessments for a completed scan.

## 5. Upload Pipeline & Security (Highest Risk)

The system accepts untrusted `.zip` files. M3 must implement the security requirements from M1 spec §5.3 and §11:

1. **Validate ZIP:** Ensure the uploaded file is a valid ZIP archive.
2. **Size Limits:** Enforce max upload size (e.g., 50MB) at the HTTP request level.
3. **Extraction Limits:**
   - Max total extracted size (e.g., 200MB) to prevent zip bombs.
   - Max file count (e.g., 5,000 files).
   - Max path depth.
4. **Path Traversal Protection:** Extracted paths must be resolved and verified to remain strictly inside the designated temporary workspace directory.
5. **Symlinks:** Reject or safely handle symbolic links.
6. **No Execution:** The worker extracts and scans files as data. It never imports or executes any extracted script.
7. **Cleanup:** The temporary extraction directory must be deleted after the scan completes or fails.

## 6. Background Worker

- A separate Python process runs continuously.
- Polls the `Scan` table for `pending` records.
- Uses PostgreSQL `SELECT ... FOR UPDATE SKIP LOCKED` to safely claim a job without race conditions.
- Extracts the ZIP to a secure temp directory.
- Calls `cipherscope_scanner.Scanner` on the directory.
- Passes the findings to `cipherscope_assessment.Assessor`.
- Saves the `Finding` and `Assessment` records to the database.
- Updates the `Scan` status to `completed` (or `failed` with an error message).
- Cleans up the temp directory.

## 7. Acceptance Criteria (Master Spec §13, M3)

- [ ] Users can register, log in, and receive a JWT.
- [ ] Passwords are hashed (no plaintext).
- [ ] Authorization prevents User A from reading User B's projects/scans.
- [ ] Users can upload a ZIP and trigger a scan.
- [ ] Worker safely extracts the ZIP without path traversal or zip bombs.
- [ ] Worker successfully runs the M1 Scanner and M2 Assessor.
- [ ] Scan results and assessments are saved to PostgreSQL.
- [ ] API returns the results correctly.
- [ ] Database migrations (Alembic) run cleanly.
- [ ] All quality checks (`pytest`, `ruff`, `mypy`) pass.
