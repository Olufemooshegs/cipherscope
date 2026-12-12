# M2 Task Tracker

**Status:** In progress

## Foundation

- [ ] Package `pyproject.toml` (`cipherscope-scanner>=0.1.0` dep only)
- [ ] `models/assessment.py` — Assessment + Classification/Priority/Confidence enums
- [ ] `models/recommendation.py` — Recommendation
- [ ] Package `__init__.py` re-exports

## Rule tables

- [ ] `registry.py` — classification keyed on (family, algorithm)
- [ ] `priority.py` — priority matrix
- [ ] `recommendations.py` — NIST recommendation mapping
- [ ] `references.py` — stable reference ID constants
- [ ] `limitations.py` — limitation-code enum

## Engines

- [ ] `explanations.py` — deterministic prose from rules
- [ ] `assessor.py` — orchestrator

## Testing

- [ ] Per-family rule tests:
  - [ ] asymmetric (RSA, ECC, Ed25519, DH, DSA)
  - [ ] symmetric (AES, ChaCha20)
  - [ ] hash (MD5, SHA-1, SHA-2 family)
  - [ ] mac (HMAC-*)
  - [ ] token (RS*, ES*, EdDSA, HS*)
  - [ ] transport (TLS versions, cipher suites, SSH)
- [ ] Priority matrix — every row asserted
- [ ] Recommendation mapping — every row asserted
- [ ] **KEM/signature boundary tests** (spec §9 hard acceptance)
- [ ] Uncertainty tests (limitations added when info missing)
- [ ] Determinism test (same finding → byte-identical Assessment)
- [ ] Scanner-to-assessor integration test (run against every M1 fixture)

## Docs

- [x] `specs/002-pqc-assessment/spec.md`
- [x] `specs/002-pqc-assessment/plan.md`
- [x] `specs/002-pqc-assessment/tasks.md`
- [ ] `specs/002-pqc-assessment/acceptance.md`
- [ ] `docs/assessment-methodology.md`
- [ ] `packages/assessment/README.md`
- [ ] `packages/assessment/CHANGELOG.md`

## Milestone gate

- [ ] `pytest` green
- [ ] `ruff check .` clean
- [ ] `mypy src` clean
- [ ] All §13 acceptance criteria verified in `acceptance.md`
