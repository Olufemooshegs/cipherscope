# CipherScope Scanner — Detection Rules

Version: aligned with `cipherscope-scanner` 0.1.0
Source of truth: `packages/scanner/src/cipherscope_scanner/rules/`
Contract: see `packages/scanner/specs/001-scanner-engine/spec.md` §5

Each rule records `rule_id`, `rule_version`, `algorithm`, `algorithm_family`,
`operation`, `confidence`, `detection_method`, `file_path`, `line_number`,
`column`, and sanitized `evidence`.

---

## Python rules (AST)

| Rule | Algorithm | Family | Operation | Confidence |
|---|---|---|---|---|
| PY-RSA-001 | RSA | asymmetric | key_generation, digital_signature, verification, encryption, decryption | high |
| PY-ECC-001 | ECC | asymmetric | key_generation, other | high |
| PY-ED25519-001 | Ed25519 | asymmetric | key_generation, other | high |
| PY-AES-001 | AES | symmetric | encryption | high |
| PY-CHACHA-001 | ChaCha20 | symmetric | encryption | high |
| PY-HMAC-001 | HMAC | mac | keyed_hash | high |
| PY-HASH-001 | MD5 | hash | hashing | high |
| PY-HASH-002 | SHA-1 | hash | hashing | high |
| PY-HASH-003 | SHA-256/384/512 | hash | hashing | high |
| PY-JWT-001 | RSA / ECDSA / EdDSA / HMAC | asymmetric / mac | token_signing | high |

Detection method: `ast`. Import aliases and `from ... import ... as ...`
are resolved through the `RuleContext.imports` map before canonical-name
matching.

---

## JavaScript / TypeScript rules (tree-sitter)

| Rule | Algorithm | Family | Operation | Confidence |
|---|---|---|---|---|
| JS-RSA-001 | RSA | asymmetric | key_generation, digital_signature, verification | high |
| JS-ECC-001 | ECC / ECDH / ECDSA | asymmetric | key_generation, key_establishment, digital_signature, verification | high |
| JS-EDDSA-001 | Ed25519 / Ed448 | asymmetric | key_generation, digital_signature | high |
| JS-AES-001 | AES | symmetric | encryption, decryption | high |
| JS-HMAC-001 | HMAC-SHA1/256/384/512/MD5 | mac | keyed_hash | high |
| JS-HASH-001 | MD5 | hash | hashing | high |
| JS-HASH-002 | SHA-1 | hash | hashing | high |
| JS-HASH-003 | SHA-256/384/512 | hash | hashing | high |
| JS-JWT-001 | RSA / ECDSA / EdDSA / HMAC | asymmetric / mac | token_signing, verification | high |

`require(...)`, `import ... from ...`, and destructuring are resolved via
the `JsTsContext.imports` map before canonical-name matching. Each rule
runs twice — once for `javascript`, once for `typescript` — with the
language field set per dispatch.

---

## Structured configuration rules (JSON / YAML / TOML)

| Rule | Algorithm | Family | Operation | Confidence |
|---|---|---|---|---|
| CFG-TLS-001 | TLS | transport | tls_config | high |
| CFG-TLS-002 | RSA / ECDH / DHE | kex | tls_config | medium |

Context-aware: TLS version keys are recognized by name (`tls_version`,
`ssl_protocol`, etc.) or by shape (`min_version` under a `tls`/`ssl`/
`https`/`crypto`/`security`/`server` parent). Bare numeric versions
(`"1.0"`, `"1.1"`) are only treated as weak TLS when the key context is
already TLS-shaped.

---

## Text-rule configuration files

| Rule | File type | Algorithm | Family | Operation | Confidence |
|---|---|---|---|---|---|
| CFG-TLS-001 | nginx, OpenSSL | TLS | transport | tls_config | high |
| CFG-TLS-002 | nginx | RSA / ECDH / DHE | kex | tls_config | medium |
| CFG-OPENSSL-001 | OpenSSL | RSA / ECDH / DHE | kex | tls_config | medium |
| CFG-SSH-001 | SSH | RSA / ECDSA / Ed25519 / DH / ECDH / X25519 | asymmetric | ssh_config | medium |
| DF-TLS-001 | Dockerfile | TLS | transport | tls_config | high |

These are line-anchored, directive-based rules. Each finding carries the
matched directive keyword as part of its sanitized evidence.

---

## Evidence handling

Every finding's `evidence` field is passed through
`cipherscope_scanner.engine.sanitizer.sanitize_evidence`, which:

- redacts PEM-encoded private keys and certificates,
- redacts `password=`, `token=`, `secret=`, `api_key=`, AWS credentials,
- redacts Bearer tokens,
- collapses newlines,
- truncates to 200 characters.

Evidence never contains filesystem-absolute paths. `file_path` is relative
to the scan root and uses POSIX separators.

---

## Detection method values

- `ast` — Python standard library AST.
- `syntax_parse` — tree-sitter parse tree.
- `config_parse` — JSON/YAML/TOML structured parser.
- `text_rule` — line-anchored regex / parser on directive-based files.

A regex is never the sole basis for interpreting Python or JS/TS source.
Text-rule detection is only used for structured formats that lack a
canonical parser (nginx, OpenSSL, SSH, Dockerfile).
