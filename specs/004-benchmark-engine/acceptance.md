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
"environment": {
  "platform": "Linux-6.18.58.1-microsoft-standard-WSL2-x86_64-with-glibc2.43",
  "python_version": "3.14.4",
  "cpu_count": 4,
  "cryptography_version": "51.0.1",
  "openssl_version": "OpenSSL 4.1.1 1 Dec 2026"
}
AC-5 — Measurements include appropriate units
Result: PASS.

Latency fields (keygen, encaps, decaps, sign, verify): milliseconds
(*_ms suffix in field name).

Size fields (public_key_bytes, private_key_bytes, signature_bytes,
ciphertext_bytes): bytes.

AC-6 — Results are reproducible within documented limitations
Result: PASS.

Known limitations documented in per-result notes:

X25519: encaps/decaps are mapped to both sides of the key exchange.

RSA-2048: sizes are DER-encoded; key generation is much slower than PQ.

ECDSA: signature size varies because DER encoding is variable length.

ML-KEM and ML-DSA: private key size is seed-form raw bytes, not the expanded
secret key.

Statistical stability depends on iteration count and system load.

AC-7 — No unsupported performance or security claims
Result: PASS.

The engine reports measured values and environment metadata only. It makes no
claim that any algorithm is "universally faster" or "more secure". The
notes field explicitly documents interpretation caveats.

AC-8 — Benchmark execution does not block API requests
Result: PASS.

crypto_bench is an independent package. It is not imported by the backend.
Benchmark runs happen via CLI in a separate process.

Sample output
Command: cipherscope-bench --iterations 3 --pretty

Key measurements on the local WSL2 (4 vCPU):

AlgorithmKeygen (mean)Sign/Encaps (mean)Public KeySignature/Ciphertext
RSA-20481,822.95 msSign: 54.61 ms294 B256 B
ECDSA-P2560.14 msSign: 0.18 ms65 B70 B
X255190.15 msEncaps: 0.30 ms32 B32 B
ML-KEM-7680.35 msEncaps: 0.12 ms1,184 B1,088 B
ML-KEM-10240.44 msEncaps: 0.13 ms1,568 B1,568 B
ML-DSA-440.33 msSign: 7.95 ms1,312 B2,420 B
ML-DSA-650.46 msSign: 0.96 ms1,952 B3,309 B
ML-DSA-870.65 msSign: 31.05 ms2,592 B4,627 B
Quality gates
text
ruff check .        # All checks passed!
mypy src            # Success: no issues found in 3 source files
pytest -q           # 5 passed
Signoff
All M4 acceptance criteria from master spec §13 are verified above.

M4 is complete.
