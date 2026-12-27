# M4 Acceptance Test — Cryptographic Benchmark Engine

**Milestone:** M4
**Spec:** `specs/004-benchmark-engine/spec.md`
**Verifier:** automated test suite + CLI execution
**Result:** PASS

---

## AC-1 — Supported algorithms execute through documented implementations

**Test:** `packages/crypto_bench/tests/test_benchmark.py` + CLI run.

**Result:** PASS.

All algorithms execute via `cryptography` 51.0.1 (bundled OpenSSL 4.1.1). Both
ML-KEM and ML-DSA are provided by OpenSSL's default provider. No `liboqs` or
external C compilation is required.

Supported:
- **KEM:** X25519 (classical baseline), ML-KEM-768, ML-KEM-1024
- **Signatures:** RSA-2048, ECDSA P-256, ML-DSA-44, ML-DSA-65, ML-DSA-87

---

## AC-2 — Operations measured correctly

**Result:** PASS.

Key generation, encapsulation/decapsulation (KEM), and signing/verification
(signatures) are all timed with `time.perf_counter()` in milliseconds. Roundtrip
correctness is asserted on every iteration (`assert shared_a == shared_b` for
KEMs; signature verification for all signature algorithms).

---

## AC-3 — Multiple iterations supported

**Test:** `cipherscope-bench --iterations N`

**Result:** PASS.

Default is 20 iterations. Command-line flag configures it. Statistics computed:
mean, median, 95th percentile.

---

## AC-4 — Environment metadata recorded

**Result:** PASS.

```json
{
  "environment": {
    "platform": "Linux-6.18.58.1-microsoft-standard-WSL2-x86_64-with-glibc2.43",
    "python_version": "3.14.4",
    "cpu_count": 4,
    "cryptography_version": "51.0.1",
    "openssl_version": "OpenSSL 4.1.1 1 Dec 2026"
  }
}
```

---

## AC-5 — Measurements include appropriate units

**Result:** PASS.

Latency fields (keygen, encaps, decaps, sign, verify): milliseconds
(*_ms suffix in field name).

Size fields (public_key_bytes, private_key_bytes, signature_bytes,
ciphertext_bytes): bytes.

---

## AC-6 — Results are reproducible within documented limitations

**Result:** PASS.

Known limitations documented in per-result notes:

X25519: encaps/decaps are mapped to both sides of the key exchange.

RSA-2048: sizes are DER-encoded; key generation is much slower than PQ.

ECDSA: signature size varies because DER encoding is variable length.

ML-KEM and ML-DSA: private key size is seed-form raw bytes, not the expanded
secret key.

Statistical stability depends on iteration count and system load.

---

## AC-7 — No unsupported performance or security claims

**Result:** PASS.

The engine reports measured values and environment metadata only. It makes no
claim that any algorithm is "universally faster" or "more secure". The
notes field explicitly documents interpretation caveats.

---

## AC-8 — Benchmark execution does not block API requests

**Result:** PASS.

crypto_bench is an independent package. It is not imported by the backend.
Benchmark runs happen via CLI in a separate process.

---

## Sample output

Command: cipherscope-bench --iterations 3 --pretty

Key measurements on the local WSL2 (4 vCPU):

| Algorithm | Keygen (mean) | Sign/Encaps (mean) | Public Key | Signature/Ciphertext |
|---|---:|---:|---:|---:|
| RSA-2048 | 1,822.95 ms | Sign: 54.61 ms | 294 B | 256 B |
| ECDSA-P256 | 0.14 ms | Sign: 0.18 ms | 65 B | 70 B |
| X25519 | 0.15 ms | Encaps: 0.30 ms | 32 B | 32 B |
| ML-KEM-768 | 0.35 ms | Encaps: 0.12 ms | 1,184 B | 1,088 B |
| ML-KEM-1024 | 0.44 ms | Encaps: 0.13 ms | 1,568 B | 1,568 B |
| ML-DSA-44 | 0.33 ms | Sign: 7.95 ms | 1,312 B | 2,420 B |
| ML-DSA-65 | 0.46 ms | Sign: 0.96 ms | 1,952 B | 3,309 B |
| ML-DSA-87 | 0.65 ms | Sign: 31.05 ms | 2,592 B | 4,627 B |

## Quality gates

```text
ruff check .        # All checks passed!
mypy src            # Success: no issues found in 3 source files
pytest -q           # 5 passed
```

## Signoff

All M4 acceptance criteria from master spec §13 are verified above.

M4 is complete.

---

## CSP-04 Remediation (R1.5) — Application Integration

The audit identified that M4 had been signed off at the *package* level
(standalone CLI, benchmark engine) without the application-level
integration the master spec also requires (§5.7: benchmark execution
interface, statistical summaries, environment metadata, benchmark
persistence integration; §5.8: benchmark interface in the frontend).

R1.5 added the missing app integration.

### Backend

- `backend/app/models/benchmark.py` — `BenchmarkRun` model
  (`benchmark_runs` table) with the same lease/heartbeat lifecycle fields
  as `Scan` (`started_at`, `heartbeat_at`, `attempt_count`, `max_attempts`,
  `worker_id`)
- `backend/alembic/versions/d2bd00e2fc12_add_benchmark_runs.py` — migration
- `backend/app/schemas/benchmark.py` — `BenchmarkRunCreate`,
  `BenchmarkRunOut`, `AlgorithmInfo`
- `backend/app/api/v1/benchmarks.py` — endpoints:
  - `GET /api/v1/benchmarks/algorithms` — catalog (PQ entries filtered by
    backend availability)
  - `POST /api/v1/benchmarks/runs` — enqueue a run (`iterations` 1–20,
    optional `algorithms[]`)
  - `GET /api/v1/benchmarks/runs` — own runs (last 50)
  - `GET /api/v1/benchmarks/runs/{id}` — detail
  - `GET /api/v1/benchmarks/runs/{id}/results` — results-only view
- `backend/app/workers/scanner_worker.py` — `claim_next_benchmark_run`,
  `process_benchmark_run`, `recover_stale_benchmark_runs` — integrated
  into the main worker loop (benchmark runs claimed after scans)

### Frontend

- `apps/web/src/app/dashboard/benchmarks/page.tsx` — list + create
  (algorithm picker, iterations, live status polling every 3 s)
- `apps/web/src/app/dashboard/benchmarks/[id]/page.tsx` — detail
  (environment metadata + results table with mean latencies and
  artifact sizes)
- `apps/web/src/app/dashboard/page.tsx` — "Benchmarks" nav link in the
  header

### Tests

`backend/tests/test_benchmarks.py` (6 tests):

- `test_list_algorithms` — catalog returns classical + PQ entries
- `test_create_run_rejects_unknown_algorithm` — 400 on unknown name
- `test_create_run_returns_pending` — 202 + `status: "pending"`
- `test_worker_processes_benchmark_run` — end-to-end: create → claim →
  process → results retrievable via API
- `test_cross_user_access_denied` — User B gets 404 on User A's run
- `test_list_runs_returns_own_only` — owner-scoped list

### Verification

At time of R1.5a commit:

```bash
cd backend && source .venv/bin/activate && \
ruff check . && mypy app && pytest -q
# 32 passed
```

(Full suite is now 37 tests after R1.5b reports; all green.)

## Status

M4 is now complete at both the package level (original AC-1 through AC-8)
and the application-integration level (this section). The master spec
§5.7 and §5.8 clauses about benchmark API, persistence, and frontend
interface are satisfied.