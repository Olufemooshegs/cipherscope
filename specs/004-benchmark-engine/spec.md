# M4 — Cryptographic Benchmark Engine Specification

**Status:** Draft
**Depends on:** `specs/000-master-spec/spec.md`
**Package:** `packages/crypto_bench` (`cipherscope_bench`)

## 1. Objective

Build an independently usable benchmark package that compares conventional and post-quantum cryptographic algorithms in a reproducible, statistically rigorous way. The engine must report latency (time taken) and artifact sizes (keys, signatures, ciphertexts) for standardized algorithms.

## 2. Tech Stack & Dependencies

- **Language:** Python 3.11+
- **Conventional Crypto:** Python's `cryptography` library (OpenSSL bindings).
- **Post-Quantum Crypto:** `liboqs-python` (Python bindings for the Open Quantum Safe C library).
- **Statistical Analysis:** `numpy` or Python's standard `statistics` module.

## 3. Benchmark Categories & Algorithms

### 3.1 Key Encapsulation Mechanisms (KEM)

- **Classical Baseline:** X25519 (ECDH)
- **Post-Quantum:** ML-KEM-512, ML-KEM-768, ML-KEM-1024 (FIPS 203)

### 3.2 Digital Signatures

- **Classical Baseline:** RSA-2048, ECDSA P-256
- **Post-Quantum:** ML-DSA-44, ML-DSA-65, ML-DSA-87 (FIPS 204), SLH-DSA-SHA2-128s (FIPS 205)

## 4. Benchmark Metrics

For each algorithm, measure:

1. **Key Generation Latency** (ms)
2. **Operation Latency** (ms):
   - KEM: Encapsulation, Decapsulation
   - Signatures: Signing, Verification
3. **Artifact Sizes** (bytes):
   - Public Key, Private Key
   - Signature (for signatures), Ciphertext (for KEMs)

## 5. Measurement Methodology

To ensure fair and reproducible benchmarks:

1. **Warm-up:** Perform 10 iterations before recording data to warm CPU caches.
2. **Iterations:** Perform 1000 iterations per operation (configurable).
3. **Isolation:** Run in a separate process/container to avoid interference from the FastAPI server or Next.js.
4. **Reporting:** Report Mean, Median, 95th percentile, and Standard Deviation.

## 6. Output Schema (v1.0)

```json
{
  "schema_version": "1.0",
  "environment": {
    "platform": "linux",
    "python_version": "3.14.0",
    "cpu_count": 8,
    "liboqs_version": "0.10.0"
  },
  "results": [
    {
      "algorithm": "ML-KEM-768",
      "category": "kem",
      "keygen_ms": {"mean": 0.15, "median": 0.14, "p95": 0.18},
      "encaps_ms": {"mean": 0.20, "median": 0.19, "p95": 0.25},
      "decaps_ms": {"mean": 0.18, "median": 0.17, "p95": 0.22},
      "public_key_bytes": 1184,
      "private_key_bytes": 2400,
      "ciphertext_bytes": 1088
    }
  ]
}
```

## 7. Security & Execution Safety

No user input: The benchmark engine takes algorithm names from a strict allowlist. No dynamic code execution.

Resource Limits: Measure a fixed number of iterations. Never run infinite loops.

Environment: Benchmarking should run independently of the M1/M2/M3 pipeline to ensure accurate timing.

## 8. Acceptance Criteria (Master Spec §13, M4)

□ Supported algorithms execute through documented implementations (e.g., liboqs).
□ Operations (KeyGen, Encaps, Decaps, Sign, Verify) are measured correctly.
□ Multiple iterations are supported to generate statistically stable results.
□ Environment metadata (OS, CPU, library versions) is recorded.
□ Measurements include appropriate units (milliseconds, bytes).
□ Results are reproducible within documented limitations.
□ No unsupported performance or security claims are made.
□ Benchmark execution does not block normal API requests.
