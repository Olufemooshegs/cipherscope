# M2 Implementation Plan — PQC Assessment and Recommendation Engine

**Status:** In progress
**Depends on:** `specs/002-pqc-assessment/spec.md`

## Architecture
Assessor (engine/assessor.py)
│
├── registry.py classification table keyed on (family, algorithm)
├── priority.py pure function -> priority band
├── recommendations.py NIST recommendation mapping
├── references.py stable reference IDs
├── limitations.py limitation-code enum
├── explanations.py deterministic prose from rules
└── models/ contract v1.0
├── assessment.py -> Assessment, Classification, Priority, Confidence
└── recommendation.py -> Recommendation

text

## Design decisions

1. **Pure function.** `Assessor.assess(finding) -> Assessment`. No I/O, no
   mutable state, no side effects. Enables deterministic testing and
   parallel-safe execution later.

2. **Rule tables, not scoring.** Classification and priority are looked up
   from explicit tables keyed on `(family, algorithm)` and
   `(classification, operation, finding_confidence)`. No weights, no
   arithmetic. Every row in the table is a policy decision that can be
   audited in `specs/002-pqc-assessment/spec.md` §7 and §8.

3. **Fail closed.** If `algorithm` or `family` is ambiguous or `unknown`,
   classify as `unknown` rather than guess. Add a limitation code
   explaining why.

4. **KEM/signature boundary enforced at the registry level.**
   Recommendations for `key_establishment` may only name
   `{ML-KEM, ...}`. Recommendations for `digital_signature` may only name
   `{ML-DSA, SLH-DSA}`. Cross-family recommendations are rejected in the
   recommendation engine *before* output, and asserted in tests. This is
   the highest-risk bug class for PQC tooling.

5. **Limitations are structured codes, not prose.** Every ambiguity
   produces a code from a closed enum. Downstream (M3 report, M5 UI) can
   render them consistently.

6. **Scanner's algorithm strings are input, not truth.**
   `"SHA-256/384/512"` is coarse. The assessor handles it explicitly
   (spec §11) rather than pretending it is `"SHA-256"`.

7. **Coupling to scanner is a single import.**
   `from cipherscope_scanner.models import Finding`. Nothing else from the
   scanner package is imported. This keeps M2 independently testable and
   lets M3 depend on M2 without pulling in scanner runtime.

## Cross-references

- Scanner contract: `specs/001-scanner-engine/spec.md` §5
- Master spec: `specs/000-master-spec/spec.md` §5.5–5.6, §13 (M2 AC)
- NIST: FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), FIPS 205 (SLH-DSA),
  NIST IR 8547 (PQC migration)

## Non-goals (unchanged from spec §2)

- No file access, parsing, or scanning.
- No persistence, HTTP API, or frontend.
- No benchmarks.
- No automatic source modification.
- No guessing at business impact.