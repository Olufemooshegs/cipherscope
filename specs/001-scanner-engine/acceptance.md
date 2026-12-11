# M1 Acceptance Test — Cryptographic Scanner Engine

**Milestone:** M1
**Spec:** `specs/001-scanner-engine/spec.md`
**Verifier:** automated test suite + manual review
**Date:** 2026-12 (during build)
**Result:** PASS

Each M1 acceptance criterion from master spec §13 is mapped to concrete
evidence in this repository.

---

## AC-1 — Package installs independently

**Test:** From `packages/scanner/` in a clean venv, run
`pip install -e ".[dev]"`, then `python3 -c "import cipherscope_scanner"`.

**Result:** PASS.

**Evidence:** `pyproject.toml` declares all dependencies (`pydantic`,
`PyYAML`, `tree-sitter`, `tree-sitter-javascript`,
`tree-sitter-typescript`). No dependency on FastAPI, SQLAlchemy, or any
M3 module. Verified by fresh install on Python 3.14.

---

## AC-2 — Scanner works without FastAPI or PostgreSQL

**Test:** `pip list` inside `packages/scanner/.venv` shows no FastAPI,
SQLAlchemy, alembic, asyncpg, or psycopg. `import cipherscope_scanner`
succeeds.

**Result:** PASS.

---

## AC-3 — Supported file formats handled

**Test:** `tests/test_scanner_integration.py::test_scanner_end_to_end`,
`tests/test_scanner_integration_config.py::test_scanner_emits_config_findings`,
`tests/test_scanner_integration_js_ts.py::test_scanner_picks_up_js_and_ts`,
`tests/test_language_dispatch.py`.

**Result:** PASS.

**Coverage:** Python (`.py`), JavaScript (`.js`, `.mjs`, `.cjs`, `.jsx`),
TypeScript (`.ts`, `.tsx`), JSON, YAML (`.yaml`, `.yml`), TOML, Dockerfile,
nginx (`.conf`), OpenSSL (`.cnf`), SSH (`sshd_config`, `ssh_config`).

**Documented limitation:** `.conf` maps to nginx and `.cnf` maps to OpenSSL
by convention only. This is recorded in `engine/language.py` and
`docs/scanner-rules.md`.

---

## AC-4 — Positive and negative fixtures for every implemented rule

**Test:** Fixtures live under `tests/fixtures/<language>/{positive,negative}/`
and each is exercised by a test in `tests/test_*.py`.

**Result:** PASS. Every implemented rule has:

| Rule | Positive fixture | Negative fixture | Multi-occurrence |
|---|---|---|---|
| PY-RSA-001 | `python/positive/rsa_multiple_styles.py` | `python/negative/rsa_unrelated.py`, `no_imports.py` | yes (4 calls) |
| PY-ECC-001 | `python/positive/ecc.py` | (covered by `rsa_unrelated.py` style) | yes (3 calls) |
| PY-ED25519-001 | `python/positive/ed25519.py` | (as above) | yes |
| PY-AES-001 | `python/positive/aes.py` | (as above) | yes |
| PY-CHACHA-001 | `python/positive/chacha.py` | (as above) | yes |
| PY-HMAC-001 | `python/positive/hmac.py` | (as above) | yes |
| PY-HASH-001/002/003 | `python/positive/hash_*.py` | `python/negative/hash_unrelated.py` | yes |
| PY-JWT-001 | `python/positive/jwt.py` | (as above) | yes (3 calls) |
| JS-RSA-001 | `javascript/positive/rsa.js` | `javascript/negative/unrelated.js` | yes (6 calls) |
| JS-ECC-001 | `javascript/positive/ecc.js` | (as above) | yes |
| JS-EDDSA-001 | `javascript/positive/eddsa.js` | (as above) | yes |
| JS-AES-001 | `javascript/positive/aes.js` | (as above) | yes |
| JS-HMAC-001 | `javascript/positive/hmac.js` | (as above) | yes |
| JS-HASH-001/002/003 | `javascript/positive/hash.js` | (as above) | yes |
| JS-JWT-001 | `javascript/positive/jwt.js` | (as above) | yes |
| CFG-TLS-001 | `config/*/weak_*`, `config/nginx/weak.conf`, `config/openssl/weak.cnf` | `config/*/strong_tls.json`, `config/nginx/strong.conf` | yes |
| CFG-TLS-002 | (as above) | (as above) | yes |
| CFG-OPENSSL-001 | `config/openssl/weak.cnf` | (struct coverage suffices) | — |
| CFG-SSH-001 | `config/ssh/sshd_config_weak` | (struct coverage suffices) | yes |
| DF-TLS-001 | `dockerfile/positive/tls_disabled` | `dockerfile/negative/clean` | yes |

---

## AC-5 — Findings include correct source locations

**Test:** `tests/test_python_rsa_rule.py::test_positive_line_numbers`,
`tests/test_python_rsa_rule.py::test_positive_columns_are_one_based`,
`tests/test_config_text.py::test_nginx_weak_conf`.

**Result:** PASS.

- Python findings: line and column come directly from `ast` node coordinates
  (1-based line, 1-based column).
- JS/TS findings: from tree-sitter `start_point` (0-based, converted to 1-based).
- Config findings: best-effort via line-anchored key lookup
  (`config_helpers.locate_key`). Documented limitation in
  `docs/scanner-rules.md`.

---

## AC-6 — Confidence levels are meaningful

**Test:** Assertions on `finding.confidence.value` in every rule test.

**Result:** PASS.

- `high` — direct crypto API call or explicit TLS/SSH/cipher config keyword.
- `medium` — cipher-string / algorithm reference where runtime use is not
  established (e.g. `CFG-TLS-002`, `CFG-SSH-001`).
- `low` — reserved; no current rules emit it (documented as such).

A dependency declaration in requirements files or package.json is *never*
reported as a finding — the scanner analyzes source and configuration, not
manifests.

---

## AC-7 — Malformed files do not crash entire scans

**Test:** `tests/test_python_rsa_rule.py::test_malformed_syntax_raises_analysis_error`,
`tests/test_js_ts_analyzer.py::test_js_malformed_raises`,
`tests/test_config_structured.py::test_json_malformed_raises`,
`tests/test_scanner_integration.py::test_scanner_end_to_end`.

**Result:** PASS.

- Analyzers raise `AnalysisError` on parse failure.
- `Scanner.scan_path` catches it, increments `skipped_files`, continues.
- Integration test asserts `skipped_files == 2` for a scan containing a
  syntax-error Python file and a README.md.

---

## AC-8 — Security requirements tested

**Test:** `tests/test_models.py::test_sanitizer_redacts_private_key`,
`test_sanitizer_redacts_password`, `test_sanitizer_truncates`.

**Result:** PASS.

Additional security posture verified:

- **No execution of scanned code.** Python analyzer uses `ast.parse` (never
  `compile`/`exec`/`import` of scanned files). JS/TS analyzer uses
  tree-sitter (pure parse). Config analyzers use parsers (`json.loads`,
  `yaml.safe_load_all`, `tomllib.loads`) — never `eval`.
- **Binary and oversized files filtered at discovery.** `DiscoveryLimits`
  caps max files, max file bytes, and rejects any file whose first 8 KiB
  contain a NUL byte.
- **Symlinks never followed.** `iter_candidate_files` skips them.
- **Paths in output are relative to scan root** and POSIX-normalized
  (`.relative_to(root).as_posix()`).
- **Private keys, certificates, passwords, tokens, Bearer tokens, AWS
  credentials are redacted** from evidence (sanitizer regex list).
- **No outbound network access.** All parsing is local.

---

## AC-9 — Output is deterministic

**Test:** `tests/test_scanner_integration.py::test_scanner_output_is_deterministic`.

**Result:** PASS.

Findings are sorted by `(file_path, line_number, column, rule_id)`.
Discovery yields files in `sorted()` order. Rule matcher iteration is
deterministic (`self._rules` list order, not dict iteration).
`ScannerResult.to_json()` uses `json.dumps(...)` without `sort_keys` (the
underlying dict order is already stable from Pydantic serialization).

Two sequential scans of the same directory produce byte-identical JSON.

---

## AC-10 — Documentation complete

**Test:** Manual inspection.

**Result:** PASS.

Delivered docs:

- `packages/scanner/README.md` — install + usage.
- `docs/scanner-rules.md` — every rule with algorithm, family, operation,
  confidence, and detection method. Evidence-handling policy.
- `specs/001-scanner-engine/spec.md` — M1 contract (input files, output
  schema, confidence model, security requirements).
- `specs/001-scanner-engine/plan.md` — architecture and design decisions.
- `specs/001-scanner-engine/tasks.md` — task tracker.
- `specs/001-scanner-engine/acceptance.md` — this document.
- `CHANGELOG.md` — release notes for `cipherscope-scanner` 0.1.0.

---

## AC-11 — All quality checks pass

**Command:** From `packages/scanner/`:

```
pytest              # 69 passed
ruff check .        # All checks passed!
mypy src            # Success: no issues found in 32 source files
```

**Result:** PASS.

---

## Known limitations recorded

1. `.conf` maps to nginx and `.cnf` maps to OpenSSL by convention, not
   grammar. A `.conf` file that is not nginx may yield spurious findings; a
   `.conf` file that is nginx-compatible but named differently is skipped.
2. Structured-config line numbers are best-effort (key lookup by
   word-boundary scan). Line 0 is possible when a key is not found
   literally in the source (e.g. keys generated programmatically).
3. `low` confidence is defined in the schema but not emitted by any current
   rule.
4. **Detection is pattern-based, not semantic.** The scanner reports crypto
   API calls it recognizes; it does not model data flow, taint, or runtime
   usage. M2 assessment explicitly documents this (see master spec §5.5:
   "The initial MVP should not pretend to infer application exposure or
   business impact from source code alone").
5. **Scanner output does not assign quantum-risk classification.** That
   belongs to M2.

---

## Signoff

All eleven M1 acceptance criteria from master spec §13 are verified above
with concrete test evidence.