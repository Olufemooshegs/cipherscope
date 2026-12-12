# M2 Acceptance Test — PQC Assessment and Recommendation Engine

**Milestone:** M2
**Spec:** `specs/002-pqc-assessment/spec.md`
**Verifier:** automated test suite + manual review
**Result:** PASS

Each M2 acceptance criterion from master spec §13 is mapped to concrete
evidence.

---

## AC-1 — Assessment consumes normalized scanner output

**Test:** `tests/test_integration_pipeline.py` scans a real directory,
feeds every finding to `Assessor.assess_many`, and asserts one assessment
per finding.

**Result:** PASS.

No file access, no parsing, no scanner analyzer is invoked from M2. The
only dependency on `cipherscope_scanner` is `from cipherscope_scanner.models
import Finding`.

---

## AC-2 — RSA classified `quantum_vulnerable`

**Test:** `test_assessor.py::test_rsa_signature_is_vulnerable_high`,
`test_integration_pipeline.py::test_rsa_is_quantum_vulnerable`.

**Result:** PASS.

---

## AC-3 — ECC classified `quantum_vulnerable`

**Test:** `test_rules.py::test_classify` — ECDSA, ECDH, Ed25519, EdDSA,
X25519 all assert `Classification.quantum_vulnerable`.

**Result:** PASS.

---

## AC-4 — Symmetric distinguished from public-key

**Test:** `test_assessor.py::test_aes_is_weakened_not_vulnerable`,
`test_chacha20_is_weakened`,
`test_integration_pipeline.py::test_aes_and_hmac_weakened_not_vulnerable`.

**Result:** PASS.

AES and ChaCha20 classify as `quantum_weakened`, never
`quantum_vulnerable`.

---

## AC-5 — Hashing distinguished from encryption and signatures

**Test:** `test_assessor.py::test_md5_is_classically_broken`,
`test_sha1_is_classically_broken`, `test_sha2_is_weakened_not_broken`.

**Result:** PASS.

MD5 and SHA-1 are `classically_broken` (not quantum_vulnerable). SHA-2 is
`quantum_weakened` (not classically_broken). Neither is confused with
encryption or signing.

---

## AC-6 — HMAC not treated as RSA/ECC; never receives signature recommendation

**Test:** `test_assessor.py::test_hmac_is_weakened_never_vulnerable_never_signed`,
`test_recommendations.py::test_hmac_never_recommends_mldsa`.

**Result:** PASS.

HMAC is `quantum_weakened` and receives `HMAC-SHA-384` as its
recommendation. It never receives ML-DSA, SLH-DSA, or ML-KEM.

---

## AC-7 — ML-KEM recommended for key establishment

**Test:** `test_recommendations.py::test_key_establishment_recommends_mlkem`
(4 parametrized cases), `test_assessor.py::test_rsa_key_establishment_is_vulnerable`.

**Result:** PASS.

---

## AC-8 — ML-DSA and SLH-DSA recommended for signature operations

**Test:** `test_recommendations.py::test_signature_recommends_mldsa`
(5 parametrized cases), `test_token_signing_recommends_mldsa`,
`test_assessor.py::test_ed25519_is_vulnerable`.

**Result:** PASS.

---

## AC-9 — ML-KEM never recommended for signatures

**Test:** `test_models.py::test_mlkem_for_signature_is_rejected` (model
validator), `test_recommendations.py::test_signature_never_recommends_mlkem`
(rule layer), `test_assessor.py::test_signature_never_recommends_mlkem`
(assessor layer), `test_integration_pipeline.py::test_kem_signature_boundary_holds_everywhere`.

**Result:** PASS.

Enforced at three layers: model construction, rule generation, assessor
output. Verified against the full pipeline.

---

## AC-10 — ML-DSA and SLH-DSA never recommended for key establishment

**Test:** `test_models.py::test_mldsa_for_key_establishment_is_rejected`,
`test_recommendations.py::test_key_establishment_never_recommends_mldsa_or_slhdsa`,
`test_assessor.py::test_key_establishment_never_recommends_signatures`.

**Result:** PASS.

---

## AC-11 — Explanations traceable to rules and references

**Test:** Every assessment includes an `explanation` string produced by
`engine/explanations.py` (a pure function of classification and mechanism)
and a `references` list from the closed `ReferenceId` enum. Unit tests
assert exact `ReferenceId` values per classification.

**Result:** PASS.

Example: an RSA signature assessment references `FIPS-204` and
`NIST-IR-8547`, matching the recommendation. An ML-KEM key-establishment
recommendation references `FIPS-203`, not `FIPS-204`.

---

## AC-12 — Uncertainty explicit

**Test:** `test_assessor.py::test_quantum_vulnerable_adds_lifetime_and_exposure`,
`test_low_finding_confidence_adds_scanner_confidence_low`,
`test_operation_other_adds_runtime_operation_not_established`,
`test_coarse_algorithm_adds_granularity_limitation`,
`test_limitations_are_deduplicated`.

**Result:** PASS.

Every `quantum_vulnerable` assessment carries `data_lifetime_unknown` and
`exposure_unknown`. Low finding confidence produces
`scanner_confidence_low`. `operation=other` produces
`runtime_operation_not_established`. Coarse algorithm names produce
`algorithm_granularity_coarse`. Codes are deduplicated in insertion order.

---

## AC-13 — All quality checks pass

**Command:** From `packages/assessment/`:
pytest # 141 passed
ruff check . # All checks passed!
mypy src # Success: no issues found in 11 source files

text

**Result:** PASS.

---

## Known limitations recorded

1. **Coarse scanner algorithms.** M1 reports `SHA-256/384/512` as a family
   and `HMAC` without the underlying hash. M2 handles this explicitly with
   the `algorithm_granularity_coarse` limitation and general
   recommendations, not fine-grained ones.

2. **`quantum_resistant` is defined but not emitted.** No M1 rule currently
   detects ML-KEM, ML-DSA, or SLH-DSA in source. When M1 adds those rules,
   `registry.py` needs corresponding rows and `_TABLE` entries. Until then,
   PQ algorithms in a target codebase are simply not detected.

3. **No business context.** Exposure, data lifetime, migration window, and
   regulatory requirements are not recoverable from source. Every
   `quantum_vulnerable` assessment records this with limitation codes. M3
   reports and M5 UI will let users layer their own context on top.

4. **Pattern-based input.** M2 classifies what M1 detected. If M1 misses a
   crypto usage (false negative) or over-reports one (false positive), M2
   inherits that error. Scanner acceptance documents the detection
   boundaries.

5. **SSH recommendations are intentionally non-specific.** Hybrid
   post-quantum KEX for SSH is still under active standardization. M2 emits
   a forward-looking recommendation (track upstream roadmaps) rather than
   naming an algorithm.

---

## Signoff

All thirteen M2 acceptance criteria from master spec §13 are verified above
with concrete test evidence.

**M2 is complete.**

**Next milestone:** M3 — Backend Platform.
