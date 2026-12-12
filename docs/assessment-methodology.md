# Assessment Methodology

CipherScope M2 assesses each scanner finding against post-quantum
cryptographic considerations. This document is the human-readable companion
to `specs/002-pqc-assessment/spec.md`.

## Pipeline
Finding (M1) -> classify -> priority -> confidence -> limitations
-> recommendations -> explanation -> Assessment

text

Each step is a pure function or lookup table. No scoring, no weights, no
inferred business context.

## Classifications

| Class | Meaning |
|---|---|
| `quantum_vulnerable` | Broken by Shor's algorithm on a sufficiently large quantum computer. RSA, ECC, EdDSA, DH, DSA, X25519. |
| `quantum_weakened` | Grover's reduces the security margin, but the mechanism is not broken outright. AES, ChaCha20, SHA-2, HMAC. |
| `classically_broken` | Already broken or deprecated today, independent of quantum computing. MD5, SHA-1, TLS 1.0/1.1, SSLv2/3. |
| `quantum_resistant` | Based on a NIST-standardized post-quantum primitive (ML-KEM, ML-DSA, SLH-DSA). No current rule emits this; reserved for findings of PQ algorithms. |
| `unknown` | Family or algorithm could not be resolved with confidence. Fail-closed result. |

`quantum_vulnerable` and `classically_broken` are **not** the same severity.
Classical breakage is exploitable today. Quantum vulnerability is exploitable
when a sufficiently large quantum computer exists -- but long-lived data and
long-lived signatures are at risk *now* under harvest-now-decrypt-later.

## Priority matrix

Priority is a pure function of `(classification, operation, finding
confidence)`. No business context enters this computation.

| Classification | Operation | Finding confidence | Priority |
|---|---|---|---|
| `classically_broken` | `tls_config`, `ssh_config` | any | **critical** |
| `classically_broken` | any other | any | **high** |
| `quantum_vulnerable` | concrete crypto op | high | **high** |
| `quantum_vulnerable` | `other` (unresolved) | high | **medium** |
| `quantum_vulnerable` | any | medium | **medium** |
| `quantum_vulnerable` | any | low | **low** |
| `quantum_weakened` | `encryption` | high | **medium** |
| `quantum_weakened` | `hashing`, `keyed_hash` | high | **low** |
| `quantum_weakened` | any | medium or low | **informational** |
| `quantum_resistant` | any | any | **informational** |
| `unknown` | any | any | **informational** |

Rationale for the two rows worth explaining:

- `classically_broken` + `tls_config` reaches `critical` because a nginx
  config or Dockerfile that explicitly enables TLS 1.0 is exploitable right
  now, on classical hardware. That is urgent regardless of quantum
  timelines.
- `quantum_vulnerable` never reaches `critical` because exposure, data
  lifetime, and migration windows cannot be recovered from source code.
  Every `quantum_vulnerable` assessment carries
  `data_lifetime_unknown` and `exposure_unknown` limitation codes so
  downstream (M3 report, M5 UI) can layer user-supplied context on top of a
  well-defined baseline.

## The KEM / signature boundary

This is the single most common mistake in post-quantum tooling, and
CipherScope enforces the boundary at three levels:

1. **Model-level** (`Recommendation` Pydantic validator): rejects an
   ML-KEM recommendation for a signature operation, and rejects ML-DSA /
   SLH-DSA for key establishment.
2. **Rule-generation level** (`recommendations_for`): signature operations
   only ever produce ML-DSA or SLH-DSA; key-establishment operations only
   ever produce ML-KEM.
3. **Acceptance tests**: asserted on every assessment in the pipeline
   integration test.

Why this matters: ML-KEM (FIPS 203) is a key-encapsulation mechanism. It
establishes a shared secret between two parties. It cannot sign. ML-DSA
(FIPS 204) and SLH-DSA (FIPS 205) are digital-signature schemes. They cannot
establish a shared secret. Recommending one for the other produces a
migration plan that does not work.

## Limitation codes

Each assessment carries zero or more `limitation` codes. These are
machine-readable and rendered deterministically by consumers.

| Code | Meaning |
|---|---|
| `runtime_operation_not_established` | The finding's `operation` is `other` or unknown; the assessor cannot determine what the algorithm is *used for*. |
| `data_lifetime_unknown` | The assessor cannot infer how long the protected data or signature must remain secure. Added to every `quantum_vulnerable` assessment. |
| `exposure_unknown` | The assessor cannot infer whether the asset is internet-facing. Added to every `quantum_vulnerable` assessment. |
| `scanner_confidence_low` | The M1 finding was low-confidence; assessment confidence is also low. |
| `algorithm_granularity_coarse` | M1 reported a coarse family (e.g. `SHA-256/384/512`, `HMAC` without the hash). Recommendations are general rather than fine-grained. |

## References

Every assessment cites stable IDs from a closed set. Short IDs, not URLs,
because URLs change.

| ID | Source |
|---|---|
| `NIST-IR-8547` | NIST IR 8547: Transition to Post-Quantum Cryptography Standards |
| `FIPS-203` | ML-KEM: Module-Lattice-Based Key-Encapsulation Mechanism |
| `FIPS-204` | ML-DSA: Module-Lattice-Based Digital Signature Algorithm |
| `FIPS-205` | SLH-DSA: Stateless Hash-Based Digital Signature Algorithm |
| `SHORS-1994` | Shor, "Algorithms for Quantum Computation: Discrete Logarithms and Factoring" |
| `GROVERS-1996` | Grover, "A Fast Quantum Mechanical Algorithm for Database Search" |
| `RFC-8446` | The Transport Layer Security (TLS) Protocol Version 1.3 |

## What M2 does not do

- It does not access files or parse code. It consumes scanner findings.
- It does not infer business impact. It records that it cannot.
- It does not modify source code or configuration.
- It does not declare an application "quantum-safe." It classifies
  individual mechanisms.
- It does not guess when information is missing. It fails closed with
  `unknown` and limitation codes.
