# M1 Implementation Plan — Cryptographic Scanner Engine

**Status:** Complete
**Depends on:** `specs/001-scanner-engine/spec.md`

## Architecture
Scanner (engine/scanner.py)
├── iter_candidate_files (engine/discovery.py)
│ filters: symlinks, binaries, oversized, dependency dirs
├── language_for (engine/language.py)
│ maps extension / filename to a language id
├── analyzers/ (per-language)
│ ├── PythonAstAnalyzer -> detection_method=ast
│ ├── JsTsAnalyzer -> detection_method=syntax_parse
│ ├── StructuredConfigAnalyzer -> detection_method=config_parse
│ ├── NginxAnalyzer -> detection_method=text_rule
│ ├── OpenSSLConfigAnalyzer -> detection_method=text_rule
│ ├── SSHConfigAnalyzer -> detection_method=text_rule
│ └── DockerfileAnalyzer -> detection_method=text_rule
├── rules/ (Rule + matchers)
│ ├── base.py -> Rule, RuleMatch, RuleContext
│ ├── js_ts_base.py -> JsTsRule, JsTsContext, matchers
│ ├── python_.py -> Python rules (PY-)
│ ├── js_ts_.py -> JS/TS rules (JS-)
│ └── init.py -> PYTHON_RULES, JS_TS_RULES, ALL_RULES
└── models/ (contract v1.0)
├── finding.py -> Finding, AlgorithmFamily, ...
└── result.py -> ScannerResult, ScanSummary

engine/sanitizer.py — mandatory redaction of evidence
cli.py — cipherscope-scan entry point

text

## Design decisions

1. **Canonical-name resolution over regex.** Every Python and JS/TS
   detection fires on a fully-resolved dotted name (e.g.
   `cryptography.hazmat.primitives.asymmetric.rsa.generate_private_key`),
   never on a token match. Aliases and `as` imports are resolved through an
   imports map built at file scope.

2. **Python rules are shared across languages via a Rule template.** A
   `JsTsRule` is duplicated at registry-time for both `javascript` and
   `typescript` using `dataclasses.replace`, so a rule's matcher logic is
   written once and dispatched per-language.

3. **Per-call algorithm override.** `RuleMatch` can override `algorithm` and
   `algorithm_family`. Rules whose algorithm is fixed (e.g. `PY-RSA-001`)
   leave overrides `None`. Rules whose algorithm depends on an argument
   (e.g. `JS-HASH-001` firing on `createHash('md5')` vs
   `createHash('sha1')`) populate them per-call. Same rule pattern, one
   matcher signature.

4. **Summary invariant:** `total_files == analyzed_files + skipped_files`.
   Every file yielded by discovery increments exactly one of analyzed/skipped.

5. **Deterministic output.** Findings sorted by
   `(file_path, line_number, column, rule_id)` in `ScannerResult.sort_findings`.
   Tests run the same scan twice and assert byte-identical JSON.

6. **Evidence is always sanitized.** No finding can be emitted with an
   unsanitized evidence string — `sanitize_evidence()` is called in every
   analyzer at the last step.

7. **Parse failure = skip, not crash.** Analyzers raise `AnalysisError`;
   the scanner converts that into `skipped_files += 1` and continues.

## Non-goals for M1 (unchanged)

- No quantum-risk classification (M2).
- No migration recommendations (M2).
- No persistence, HTTP API, frontend (M3/M5).
- No benchmark logic (M4).
