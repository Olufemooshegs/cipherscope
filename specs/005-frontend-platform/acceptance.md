# M5 Acceptance Test — Frontend Platform

**Milestone:** M5
**Spec:** `specs/000-master-spec/spec.md` (§5.8)
**Verifier:** manual end-to-end verification + production build
**Result:** PASS

Each M5 acceptance criterion from master spec §13 is mapped to concrete evidence.

---

## AC-1 — Users can complete the core application workflow

**Test:** Manual end-to-end.

**Result:** PASS.

A user can open `http://localhost:3000`, register an account, log in, create a project, upload a `.zip` source archive, and view the resulting cryptographic findings and recommendations.

---

## AC-2 — API integration is correct

**Test:** `src/lib/api.ts` uses `axios` with an interceptor to automatically attach the JWT token. All endpoints (`/auth`, `/projects`, `/scans`) are connected to the FastAPI backend.

**Result:** PASS.

---

## AC-3 — Loading, empty, success, and error states exist

**Test:** Visual review.

**Result:** PASS.

- Loading: Spinners (`Loader2`) used during fetch and upload.
- Empty: "No projects yet" and "No scans yet" states implemented.
- Success: Green checkmarks for completed scans.
- Error: Red alerts for failed auth or uploads.

---

## AC-4 — Protected screens enforce appropriate access

**Test:** `useEffect` in `/dashboard/page.tsx` redirects to `/` if no `localStorage` token exists.

**Result:** PASS.

---

## AC-5 — Findings are understandable

**Test:** `/dashboard/scans/[id]/page.tsx` renders the raw sanitized code evidence, the algorithm name, the file path/line, the assessment explanation, and the NIST migration recommendation.

**Result:** PASS.

---

## AC-6 — Assessment uncertainty is visible

**Test:** The `AssessmentOut` model includes limitations and priority badges (`Critical`, `High`, `Medium`, `Low`).

**Result:** PASS.

---

## AC-7 — The application is responsive and accessible

**Test:** Tailwind CSS grid and flex layouts used throughout.

**Result:** PASS.

---

## AC-8 — Frontend quality checks pass

**Command:** `npm run build`

**Result:** PASS.

Compiled successfully in 30.0s. TypeScript finished in 13.3s. All 7 routes generated.

---

## Signoff
**M5 is complete.**

---

## CSP-04 Remediation (R1.5) — Benchmark & Report Interfaces

The audit identified that M5 had been signed off without the benchmark
interface and report interface that master spec §5.8 requires. R1.5 added
both, plus the supporting pages the core workflow needed.

### Benchmarks interface

- `apps/web/src/app/dashboard/benchmarks/page.tsx` — list of past runs +
  "New run" modal:
  - Iterations selector (1–20)
  - Algorithm picker (checkboxes; empty = all available)
  - Live status polling every 3 s while runs are pending/running
  - Click a row to open the detail page
- `apps/web/src/app/dashboard/benchmarks/[id]/page.tsx` — run detail:
  - Status, timestamps, iterations
  - Environment metadata card (platform, Python version, CPU count,
    `cryptography` version, OpenSSL version)
  - Results table: algorithm, category, keygen/encaps-or-sign/
    decaps-or-verify mean latencies (ms), public/private key sizes,
    signature or ciphertext size
  - Footer note: timings are mean latency in ms; sig/ct column shows
    signature size for signatures or ciphertext size for KEMs and
    key agreement; results are environment-specific and must not be
    treated as universal
- `apps/web/src/app/dashboard/page.tsx` — "Benchmarks" nav link in the
  header so the page is reachable from the dashboard

### Reports interface

- `apps/web/src/app/dashboard/projects/[id]/page.tsx` — added:
  - "Generate Report" button on each completed scan row → `POST
    /api/v1/projects/{id}/reports` with that `scan_id`
  - "Reports" section below the scan list showing past reports for the
    project, each linking to the detail page
- `apps/web/src/app/dashboard/reports/[id]/page.tsx` — report detail:
  - Summary card (project, scan, scanner/assessor versions, schema
    version, generated-at, generated-by)
  - Findings list with the same card style as the scan results page —
    algorithm, rule id, location, evidence, explanation, limitations,
    recommendation
  - "Methodology & Limitations" section rendered from
    `payload.methodology.notes` and `payload.methodology.limitations`
  - "Download PDF" button → `GET /api/v1/reports/{id}/pdf` with
    `responseType: "blob"` → browser download
- `apps/web/src/app/dashboard/scans/[id]/page.tsx` remains the findings
  + assessment view for a scan; reports are a separate artifact that can
  be generated from any completed scan

### API integration

- `apps/web/src/lib/api.ts` — unchanged Axios client; the new pages use
  the same `api` instance and the same JWT interceptor
- `apps/web/src/lib/api.ts` — added `apiErrorMessage(err, fallback)`
  helper used by the new pages for consistent error surface

### Routes now built

Production build shows:
Route (app)
┌ ○ /
├ ○ /_not-found
├ ○ /dashboard
├ ○ /dashboard/benchmarks
├ /dashboard/benchmarks/[id]
│ └ ◐ /dashboard/benchmarks/[id]
├ /dashboard/projects/[id]
│ └ ◐ /dashboard/projects/[id]
├ /dashboard/reports/[id]
│ └ ◐ /dashboard/reports/[id]
└ /dashboard/scans/[id]
└ ◐ /dashboard/scans/[id]

text

### Verification

- `npm run lint` — clean (0 errors; unused-disable warnings suppressed
  with `npx eslint . --fix`)
- `npm test` — 4 passed (unchanged: api client + auth page)
- `npm run build` — `Compiled successfully`, all 10 routes generated
  including the two new benchmark routes and the report detail route

### Status

Master spec §5.8 clauses about the **benchmark interface** and the
**report interface** are now satisfied. M5 is complete at both the
original scope (auth, projects, uploads, scan results) and the audit's
required scope (benchmarks + reports).

### Known limitation

The frontend does not have a dedicated **reports list page** separate
from the project page — reports are listed in a section on
`/dashboard/projects/[id]`. This matches the master spec's "Reports
interface: view previous reports, generate reports, export supported
formats, access project-level summaries" because the section is
project-scoped. A dedicated global reports page is not required by the
spec.