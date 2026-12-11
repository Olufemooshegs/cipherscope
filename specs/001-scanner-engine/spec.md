# M1 — Cryptographic Scanner Engine Specification

**Status:** Draft
**Depends on:** 000-master-spec/spec.md
**Package:** `packages/scanner` (`cipherscope_scanner`)

## 1. Objective

Build an independently installable, importable cryptographic discovery
package that:

- Inspects Python, JavaScript, TypeScript, JSON, YAML, TOML, Dockerfile,
  Nginx, OpenSSL, and SSH configuration files.
- Produces deterministic, normalized findings with evidence and confidence.
- Never imports, executes, or evaluates uploaded code.
- Has no dependency on FastAPI, PostgreSQL, the web app, or the database.

## 2. Non-goals for M1

- No quantum-risk classification (belongs to M2).
- No migration recommendations (belongs to M2).
- No persistence, no HTTP API, no frontend.
- No benchmark logic.

## 3. Supported targets (initial)

Languages: Python, JavaScript, TypeScript.
Configs: JSON, YAML, TOML, Dockerfile, Nginx conf, OpenSSL conf, SSH conf.

## 4. Detection approach

- Python: `ast` module. Import resolution, alias mapping, call-expression
  and attribute analysis, keyword-argument inspection.
- JS/TS: syntax-aware parser (e.g. `tree-sitter` or `esprima` equivalent).
  Regex may only supplement structured parsing, never replace it for code.
- Config: appropriate structured parsers first; rule-based text analysis only
  where no parser exists (Dockerfile, Nginx, SSH).

## 5. Output contract (v1.0 — locked for M1)

```json
{
  "schema_version": "1.0",
  "scanner_version": "0.1.0",
  "scan_id": "string",
  "summary": {
    "total_files": 0,
    "analyzed_files": 0,
    "skipped_files": 0,
    "total_findings": 0
  },
  "findings": [
    {
      "rule_id": "PY-RSA-001",
      "rule_version": "1",
      "algorithm": "RSA",
      "algorithm_family": "asymmetric",
      "operation": "digital_signature",
      "file_path": "app/auth.py",
      "line_number": 42,
      "column": 12,
      "language": "python",
      "confidence": "high",
      "evidence": "sanitized excerpt",
      "detection_method": "ast"
    }
  ]
}

Field rules:

algorithm_family ∈ {asymmetric, symmetric, hash, mac, kex, signature, token, transport, unknown}

operation ∈ {digital_signature, key_establishment, encryption, hashing, keyed_hash, token_signing, tls_config, ssh_config, key_generation, verification, other}

confidence ∈ {high, medium, low}

detection_method ∈ {ast, syntax_parse, config_parse, text_rule}

Output must be deterministic: stable sort by (file_path, line, column, rule_id).

All evidence is sanitized: no private keys, passwords, tokens, env secrets.

6. Detection rules — first implementation set
Python (AST)

PY-RSA-001 — RSA key generation / signing / verification / encryption

PY-ECC-001 — ECDSA / ECDH / elliptic-curve key generation

PY-ED25519-001 — Ed25519 signatures

PY-AES-001 — AES symmetric encryption

PY-CHACHA-001 — ChaCha20 / Poly1305

PY-HASH-001 — MD5 usage

PY-HASH-002 — SHA-1 usage

PY-HASH-003 — SHA-256/384/512 usage

PY-HMAC-001 — HMAC usage

PY-JWT-001 — JWT signing with RS*/ES*/HS*/EdDSA

Config

CFG-TLS-001 — weak/legacy TLS versions

CFG-TLS-002 — RSA / ECDHE cipher suites

CFG-SSH-001 — SSH host-key / KEX algorithm references

CFG-OPENSSL-001 — OpenSSL cipher string references

JS/TS rules are introduced after the Python pipeline is stable.

7. Confidence model
High — direct crypto API call or explicit algorithm config.

Medium — meaningful config or reference where runtime use is not proven.

Low — dependency declarations or weakly contextualized references.

A dependency declaration is never High-confidence "in use".

8. Security requirements
Never import uploaded modules.

Never exec / eval uploaded code.

Parse files as data only.

Bounded file size and file count per scan.

Malformed files → skipped with reason, never crash the scan.

Evidence redaction mandatory (regex scrub for BEGIN *PRIVATE KEY*,
password=, token=, secret=, aws_secret_access_key, etc.).

Paths in output are relative to the scan root, never absolute host paths.

9. Testing requirements
Every rule must have:

positive fixture

negative fixture

(where applicable) multi-occurrence fixture

expected line numbers verified

alias / import-form fixtures

Plus scanner-level tests:

deterministic output

malformed/encoding tests

large-file handling

skip-reason capture

evidence redaction tests

10. Acceptance criteria (from master spec §13, M1)
Installs independently (pip install -e .)

Runs without FastAPI or PostgreSQL

Handles all supported formats

Every implemented rule has pos/neg fixtures

Correct source locations

Meaningful confidence

Malformed files don't crash scans

Security tests pass

Deterministic output

Docs complete

Quality checks (ruff, mypy, pytest) pass

11. Public API (M1)
python
from cipherscope_scanner import Scanner

scanner = Scanner(scan_id="scan_abc")
result = scanner.scan_path("/path/to/extracted/project")
# result is a ScannerResult (pydantic) serializable via .model_dump()
json_payload = result.to_json()
12. Learning objectives
Read Python AST: ast.parse, ast.walk, ast.Call, ast.Attribute, ast.alias, ast.ImportFrom.

Understand why AST beats regex for code (aliasing, kwargs, chained attributes).

Understand sanitized evidence design for security-sensitive tools.

Understand deterministic pipeline design (stable ordering, versioned rules).