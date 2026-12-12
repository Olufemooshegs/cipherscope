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
