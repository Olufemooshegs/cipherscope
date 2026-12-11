# M1 Task Tracker

**Status:** Complete

## Foundation

- [x] Package `pyproject.toml` with src layout
- [x] `models/finding.py` — Finding + enums
- [x] `models/result.py` — ScannerResult + ScanSummary + deterministic sort
- [x] `engine/sanitizer.py` — evidence redaction
- [x] Package `__init__.py` re-exports
- [x] `engine/errors.py` — AnalysisError

## Discovery & orchestration

- [x] `engine/discovery.py` — bounded, sorted walk with filters
- [x] `engine/language.py` — file → language dispatch
- [x] `engine/scanner.py` — orchestration + summary invariant

## Rule infrastructure

- [x] `rules/base.py` — Rule, RuleMatch (per-call overrides), RuleContext
- [x] `rules/base.py` — canonical_name_matcher, canonical_name_kwarg_matcher
- [x] `rules/js_ts_base.py` — JsTsRule, JsTsContext, matchers
- [x] `rules/__init__.py` — PYTHON_RULES, JS_TS_RULES, ALL_RULES

## Python rules (AST)

- [x] PY-RSA-001
- [x] PY-ECC-001
- [x] PY-ED25519-001
- [x] PY-AES-001
- [x] PY-CHACHA-001
- [x] PY-HMAC-001
- [x] PY-HASH-001 (MD5)
- [x] PY-HASH-002 (SHA-1)
- [x] PY-HASH-003 (SHA-2 family)
- [x] PY-JWT-001 (PyJWT with algorithm kwarg)

## JavaScript / TypeScript rules (tree-sitter)

- [x] JS-RSA-001
- [x] JS-ECC-001
- [x] JS-EDDSA-001
- [x] JS-AES-001
- [x] JS-HMAC-001
- [x] JS-HASH-001/002/003
- [x] JS-JWT-001

## Config rules

- [x] CFG-TLS-001 (JSON/YAML/TOML/nginx/OpenSSL)
- [x] CFG-TLS-002 (JSON/YAML/TOML/nginx cipher strings)
- [x] CFG-OPENSSL-001 (openssl.cnf cipher strings)
- [x] CFG-SSH-001 (sshd_config / ssh_config)
- [x] DF-TLS-001 (Dockerfile TLS-bypass env vars)

## CLI & packaging

- [x] `cipherscope-scan` entry point
- [x] `--scan-id`, `--json-out`, `--fail-on` flags
- [x] Independent install (`pip install -e ".[dev]"` in package dir only)

## Testing

- [x] Per-rule positive fixture
- [x] Per-rule negative fixture
- [x] Multi-occurrence fixtures
- [x] Malformed input fixtures
- [x] Deterministic-output test
- [x] Summary invariant test
- [x] Evidence sanitization tests
- [x] Language dispatch tests
- [x] End-to-end Scanner tests (Python, config, JS/TS)

## Docs

- [x] `docs/scanner-rules.md`
- [x] `specs/001-scanner-engine/spec.md`
- [x] `specs/001-scanner-engine/plan.md`
- [x] `specs/001-scanner-engine/tasks.md`
- [x] `specs/001-scanner-engine/acceptance.md` (this milestone's signoff)
- [x] `packages/scanner/README.md`
- [x] `CHANGELOG.md`
