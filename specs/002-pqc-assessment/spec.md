# M2 — PQC Assessment and Recommendation Engine Specification

**Status:** Draft
**Depends on:** `specs/000-master-spec/spec.md`, `specs/001-scanner-engine/spec.md`
**Package:** `packages/assessment` (`cipherscope_assessment`)

## 1. Objective

Turn normalized M1 scanner findings into contextual post-quantum assessments
and migration recommendations. Given a `Finding`, produce an `Assessment`
that classifies its quantum security posture, explains *why*, assigns a
rule-based migration priority, and points to concrete NIST-standardized
migration paths.

The assessor is a pure function of `Finding` → `Assessment`. It never reads
uploaded files, never inspects source, never depends on the scanner's
analyzers. It only consumes the versioned output contract from M1.

## 2. Non-goals for M2

- No file access, no parsing, no scanning.
- No persistence, no HTTP API, no frontend.
- No benchmarks.
- No automatic source modification.
- No guessing at business impact. Uncertainty about exposure, data lifetime,
  or migration feasibility is recorded as a limitation, not resolved.
- No fabricated quantum-security claims beyond cited NIST publications and
  public cryptographic literature.

## 3. Input — M1 scanner findings

The assessor consumes a list of `Finding` objects from M1 contract v1.0
(imported from `cipherscope_scanner.models.Finding`). The `Finding` model is
the sole input type.

## 4. Output contract (v1.0)

Two models, both versioned and deterministic.

### 4.1 `Assessment`

1:1 with a `Finding`.

```json
{
  "schema_version": "1.0",
  "assessor_version": "0.1.0",
  "finding": { "...": "the original Finding, unchanged" },
  "classification": "quantum_vulnerable",
  "priority": "high",
  "confidence": "high",
  "explanation": "RSA is vulnerable to Shor's algorithm. ...",
  "references": ["NIST IR 8547", "FIPS 204"],
  "limitations": ["runtime_operation_not_established"],
  "recommendations": [ { "...": "Recommendation" } ]
}
```

`classification` ∈
`quantum_vulnerable | quantum_weakened | classically_broken | quantum_resistant | unknown`

`priority` ∈ `critical | high | medium | low | informational`

`confidence` (assessment confidence, separate from finding confidence) ∈
`high | medium | low`

`references`: short, stable identifiers pointing to NIST publications and
public cryptographic literature (e.g. `NIST-IR-8547`, `FIPS-203`,
`FIPS-204`, `FIPS-205`, `SHORS-1994`, `GROVERS-1996`). Never URLs whose
content we don't control.

`limitations`: machine-readable codes for what the assessment could *not*
determine. Initial set: `runtime_operation_not_established`,
`data_lifetime_unknown`, `exposure_unknown`, `scanner_confidence_low`,
`algorithm_granularity_coarse`.

### 4.2 `Recommendation`

0..N per `Assessment`.

```json
{
  "title": "Migrate RSA signatures to ML-DSA or SLH-DSA",
  "description": "RSA-based digital signatures are vulnerable to Shor's algorithm...",
  "recommended_algorithm": "ML-DSA",
  "recommended_operation": "digital_signature",
  "priority": "high",
  "references": ["FIPS 204", "FIPS 205"],
  "engineering_considerations": [
    "Signature sizes are larger than RSA; update protocol limits.",
    "Hybrid deployment is common during migration."
  ]
}
```

`recommended_algorithm`: `ML-KEM | ML-DSA | SLH-DSA | AES-256 | ChaCha20 |
SHA-384 | SHA-512 | HMAC-SHA-384 | HMAC-SHA-512 | TLS-1.3 | none`

`recommended_algorithm` may be `null` when the correct action is "investigate
further" rather than a specific replacement (e.g. unknown-operation findings).

## 5. Classification taxonomy

Each assessment assigns exactly one classification.

| Class | Meaning | Applies to |
|---|---|---|
| `quantum_vulnerable` | Broken by Shor's algorithm on a sufficiently large quantum computer. | RSA, ECC (ECDSA, ECDH, ECIES), Ed25519/Ed448, DH, DSA |
| `quantum_weakened` | Grover's algorithm reduces effective security margin, but the algorithm is not broken outright. Migration improves margin; it is not an immediate break. | AES (all sizes), ChaCha20, SHA-2, SHA-3, HMAC |
| `classically_broken` | Already broken or deprecated in classical computing, independent of quantum. | MD5, SHA-1, DES, 3DES, SSLv2/3, TLS 1.0/1.1 |
| `quantum_resistant` | Not known to be broken by either Shor's or Grover's with practical parameters. | ML-KEM, ML-DSA, SLH-DSA (when detected) |
| `unknown` | Algorithm or operation could not be resolved reliably. | Unrecognized algorithms, opaque references |

`quantum_vulnerable` is *not* the same severity as `classically_broken`.
Classical breakage is exploitable today. Quantum vulnerability is exploitable
when a sufficiently large quantum computer exists — which means long-lived
data and long-lived digital signatures are at risk *now* even before that
machine exists (harvest-now-decrypt-later).

## 6. Threat model — per family

### 6.1 Public-key cryptography (asymmetric)

RSA, ECC, and finite-field DH/DSA rely on integer factorization or discrete
logarithm. Shor's algorithm breaks these in polynomial time on a sufficiently
large quantum computer. **Classification: `quantum_vulnerable`.**

This is the highest-signal category in M2. Signatures and key-establishment
operations in this family are the primary reason CipherScope exists.

### 6.2 Symmetric cryptography

AES and ChaCha20 are not broken by Shor's algorithm. Grover's algorithm
reduces the effective security strength of an *n*-bit key to roughly *n/2*
bits of classical-equivalent work. For AES-128 this means ~64 bits of
post-quantum security — insufficient for a long-lived high-value key. For
AES-256 this means ~128 bits — considered adequate.

**Classification: `quantum_weakened`.** Migration to AES-256 (or ChaCha20,
which uses a 256-bit key) restores the margin.

### 6.3 Hash functions

SHA-256, SHA-384, SHA-512, SHA-3 are not broken by Shor's. Grover's reduces
preimage strength by roughly half. Practical impact depends on the hash
length and the application. SHA-256 preimage under Grover is ~128 bits,
still considerable but with less margin than the classical 256 bits.

**Classification: `quantum_weakened`.** Move to SHA-384 or SHA-512 where the
output size allows it.

### 6.4 Message authentication (HMAC)

HMAC-SHA-256, HMAC-SHA-512 etc. inherit the hash function's quantum
posture. They are **not** broken by Shor's algorithm and are **not**
equivalent to RSA or ECC signatures, even when both are called
"authentication."

HMAC is a shared-secret mechanism. It cannot substitute for a public-key
signature in non-repudiation scenarios. The assessment engine must never
recommend ML-DSA or SLH-DSA for an HMAC finding, and must never recommend
ML-KEM for a signature finding.

**Classification: `quantum_weakened`**, following the underlying hash.

### 6.5 JWT signing

JWT algorithms split across families:

- `RS256/384/512` → RSA → `quantum_vulnerable`
- `ES256/384/512` → ECDSA → `quantum_vulnerable`
- `EdDSA` → Ed25519/Ed448 → `quantum_vulnerable`
- `HS256/384/512` → HMAC → `quantum_weakened`

The M1 scanner already resolves JWT algorithms to the correct
`algorithm` and `algorithm_family` on the finding, so the assessor treats
JWT findings identically to their underlying algorithm.

### 6.6 Transport configuration (TLS/SSH)

Findings from `CFG-TLS-001`, `CFG-TLS-002`, `CFG-OPENSSL-001`,
`CFG-SSH-001`, `DF-TLS-001` describe *configuration*, not live runtime.
Assessment classifies based on the *referenced mechanism*:

- Weak TLS/SSL version (TLS 1.0/1.1, SSLv2/3) → `classically_broken`.
- RSA or ECDHE cipher reference → `quantum_vulnerable`.
- Modern TLS 1.3 with AES-GCM and X25519 → `quantum_weakened` (X25519 is
  quantum-vulnerable; AES-256-GCM is quantum-weakened). Recommendation:
  hybrid key exchange (X25519 + ML-KEM) as standardized in production
  deployments; TLS 1.3 with ML-KEM hybrid groups.

## 7. Assessment rules per family

A deterministic rule table. Given `(algorithm_family, algorithm, operation,
finding_confidence)`, produce exactly one `(classification, priority,
confidence, references, limitations)` tuple.

| Family | Algorithm | Classification | Notes |
|---|---|---|---|
| asymmetric | RSA | quantum_vulnerable | Shor's |
| asymmetric | ECC / ECDSA / ECDH | quantum_vulnerable | Shor's |
| asymmetric | Ed25519 / Ed448 | quantum_vulnerable | Shor's |
| asymmetric | DH / DSA | quantum_vulnerable | Shor's |
| kex | RSA / ECDH / DHE / X25519 | quantum_vulnerable | Shor's |
| symmetric | AES | quantum_weakened | Grover's; AES-256 preferred |
| symmetric | ChaCha20 | quantum_weakened | 256-bit key; stronger margin |
| hash | MD5, SHA-1 | classically_broken | Already broken |
| hash | SHA-256, SHA-384, SHA-512 | quantum_weakened | Grover's on preimage |
| mac | HMAC-* | quantum_weakened | Follows hash; NOT asymmetric |
| token | RSA, ECDSA, EdDSA | quantum_vulnerable | JWT asymmetric |
| token | HMAC | quantum_weakened | JWT symmetric |
| transport | TLS with weak version | classically_broken | TLS 1.0/1.1, SSL |
| transport | TLS with RSA/ECDHE | quantum_vulnerable | Shor's on KEX |
| transport | SSH with RSA/ECDSA/Ed25519 | quantum_vulnerable | Shor's |
| transport | SSH with X25519 | quantum_vulnerable | Shor's |
| any | unknown algorithm | unknown | Cannot classify |

Rules are keyed on `algorithm_family` first, then on `algorithm` where the
family alone is ambiguous. If a family is ambiguous (e.g. `token` without a
resolved algorithm) the assessor must **fail closed** — classify `unknown`
rather than guess.

## 8. Migration priority matrix

Priority is a pure function of `(classification, operation,
finding_confidence)`. No inferred business context enters this computation.
Any business-context dependency is captured as a `limitation`, not as a
priority change.

| Classification | Operation | Finding confidence | Priority |
|---|---|---|---|
| classically_broken | tls_config, ssh_config | any | **critical** |
| classically_broken | any | any | **high** |
| quantum_vulnerable | digital_signature, key_establishment, token_signing, encryption, key_generation, tls_config, ssh_config | high | **high** |
| quantum_vulnerable | any | medium | **medium** |
| quantum_vulnerable | any | low | **low** |
| quantum_weakened | encryption (AES-128 / 3DES) | high | **medium** |
| quantum_weakened | encryption (AES-256 / ChaCha20) | high | **low** |
| quantum_weakened | hashing, keyed_hash | high | **low** |
| quantum_weakened | any | medium or low | **informational** |
| quantum_resistant | any | any | **informational** |
| unknown | any | any | **informational** |

Rationale for `classically_broken` + `tls_config` = critical: a TLS config
in a Dockerfile or nginx conf that explicitly enables TLS 1.0 is an
*immediately exploitable* misconfiguration today, not a future one.
Transport-level classical breakage warrants immediate attention regardless
of quantum timelines.

Rationale for `quantum_vulnerable` never reaching `critical` without
business context: exposure, data lifetime, and migration windows are not
recoverable from source. `limitations: ["exposure_unknown",
"data_lifetime_unknown"]` is added to every `quantum_vulnerable`
assessment so downstream consumers can prioritize with their own context.

**Assessment confidence** is derived from finding confidence plus whether
the operation is fully resolved:

| Situation | Assessment confidence |
|---|---|
| Finding confidence `high`, operation concrete | high |
| Finding confidence `high`, operation `other` | medium |
| Finding confidence `medium` | medium |
| Finding confidence `low` | low |
| Family ambiguous, algorithm resolved | medium |
| Family and algorithm both ambiguous | low |

## 9. Recommendation mapping — NIST standards

| Detected | Recommended | Reference |
|---|---|---|
| RSA digital_signature / verification | ML-DSA (primary), SLH-DSA (hash-based alternative) | FIPS 204, FIPS 205 |
| RSA key_establishment / encryption | ML-KEM (usually as hybrid with a classical KEX during transition) | FIPS 203 |
| ECDSA / ECDH / EdDSA digital_signature | ML-DSA (primary), SLH-DSA (hash-based alternative) | FIPS 204, FIPS 205 |
| ECDH / X25519 key_establishment | ML-KEM as hybrid | FIPS 203 |
| AES-128 | AES-256 | — (symmetric; no NIST PQC replacement) |
| AES-256 | (no change; note Grover's) | — |
| ChaCha20-256 | (no change; note Grover's) | — |
| SHA-256 | SHA-384 or SHA-512 | — |
| SHA-384 / SHA-512 | (no change; note Grover's) | — |
| HMAC-SHA-256 | HMAC-SHA-384 or HMAC-SHA-512 | — |
| MD5 / SHA-1 | SHA-256/384/512 (classical fix first) | — |
| Weak TLS version | TLS 1.3 | RFC 8446 |
| TLS with RSA/ECDHE cipher | TLS 1.3 with hybrid X25519 + ML-KEM groups | FIPS 203, IETF drafts |
| SSH with RSA/ECDSA/Ed25519 | SSH with hybrid PQ KEX (when available) — flag as forward-looking | — |

**Critical rule:** ML-KEM is a key-encapsulation mechanism. It is never
recommended for digital signature operations. ML-DSA and SLH-DSA are
digital-signature schemes. They are never recommended for key-establishment
operations. Violating this is a bug, and will fail an acceptance test.

## 10. Uncertainty handling

Every assessment carries a `limitations` list. Missing information is
**never** guessed. The initial limitation codes:

- `runtime_operation_not_established` — operation is `other`, unknown, or
  ambiguous in the finding.
- `data_lifetime_unknown` — we cannot infer how long the protected data or
  signature must remain secure. Added to all `quantum_vulnerable`
  assessments.
- `exposure_unknown` — we cannot infer whether the asset is internet-facing.
  Added to all `quantum_vulnerable` assessments.
- `scanner_confidence_low` — finding confidence is `low`.
- `algorithm_granularity_coarse` — scanner reported a coarse algorithm name
  (e.g. `SHA-256/384/512`, `HMAC` without the hash function) that prevents
  finer-grained recommendation.

When a limitation prevents picking a specific recommendation, set
`recommended_algorithm: null` and explain in `engineering_considerations`.

## 11. Scanner limitations affecting M2

M1's output is the input to M2. Known limitations that M2 must handle:

- `PY-HASH-003` reports `algorithm = "SHA-256/384/512"` (coarse
  granularity). M2 classifies as `quantum_weakened` and recommends
  SHA-384/512 at the *general* level. Marks
  `limitation: algorithm_granularity_coarse`.
- `PY-HMAC-001` and `JS-HMAC-001` may report `algorithm = "HMAC"` without
  the underlying hash. M2 classifies as `quantum_weakened` conservatively.
- Structured-config findings may have `line_number = 0`. M2 does not use
  line numbers for classification.

None of these block M2. They are noted so consumers understand the
classification floor.

## 12. Testing requirements

### 12.1 Rule tests (per algorithm family)

- Positive: each algorithm family, each operation, classified correctly.
- Priority: matrix produces expected priority for each row.
- Recommendations: mapping produces correct NIST algorithm per input.
- Non-confusion: HMAC is never classified as asymmetric; ML-KEM is never
  recommended for signatures; ML-DSA/SLH-DSA are never recommended for
  key establishment.
- Uncertainty: missing operation → limitation added, priority downgraded
  appropriately.
- Determinism: same input → byte-identical output across runs.

### 12.2 Integration tests

- M1 scanner output → M2 assessor → valid `Assessment` objects for every
  fixture in `packages/scanner/tests/fixtures/`.
- Full M1 → M2 pipeline produces a stable, serializable result.

### 12.3 Quality gates

- `pytest`, `ruff check .`, `mypy src` all pass.

## 13. Acceptance criteria (master spec §13, M2)

- [ ] Assessment consumes normalized scanner output (no file access).
- [ ] RSA classified `quantum_vulnerable`.
- [ ] ECC classified `quantum_vulnerable`.
- [ ] Symmetric distinguished from public-key: AES/ChaCha → `quantum_weakened`, never `quantum_vulnerable`.
- [ ] Hashing distinguished from encryption and signatures.
- [ ] HMAC never classified as RSA/ECC and never receives ML-DSA/SLH-DSA as a recommendation.
- [ ] ML-KEM recommended for relevant key-establishment use cases.
- [ ] ML-DSA and SLH-DSA recommended for signature operations.
- [ ] ML-KEM is never recommended for signature operations.
- [ ] ML-DSA and SLH-DSA are never recommended for key establishment.
- [ ] Explanations traceable to rules and references.
- [ ] Uncertainty explicit (limitation codes present when info missing).
- [ ] All quality checks pass.

## 14. Learning objectives

- Read and reason about Shor's and Grover's algorithms at the level needed
  to justify classification decisions — not to prove them.
- Understand FIPS 203/204/205 scopes and why KEM and signature standards
  are not interchangeable.
- Design rule-based decision tables that avoid arbitrary scoring.
- Model uncertainty as a first-class output rather than as prose caveats.
- Build pure functions that operate on versioned contracts without leaking
  concerns across package boundaries.

## 15. Package dependencies

`cipherscope-assessment` depends on `cipherscope-scanner>=0.1.0` **only**
for the `Finding` model import. It does not use any analyzer, parser, or
scanner runtime. This is intentional: the contract type is the coupling,
not the implementation.