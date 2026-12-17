# Security Policy

## Supported versions

CipherScope is pre-1.0. Only the latest release of each component is
supported with security fixes.

| Component | Supported |
|---|---|
| `cipherscope-scanner` | Latest `0.1.x` |

## Reporting a vulnerability

**Do not open a public GitHub issue for security problems.**

Use GitHub Security Advisories:
`https://github.com/Olufemooshegs/cipherscope/security/advisories/new`

Include:

- Description of the issue.
- Steps to reproduce.
- Affected component and version.
- Proof-of-concept input files if applicable.
- Whether the issue is already public.

## What to expect

- Acknowledgment within 72 hours.
- Triage within 7 days.
- Fix or mitigation plan within 30 days for high-severity issues.
- Coordinated disclosure with credit.

This is solo-maintained; timelines are targets, not guarantees.

## In scope

- Parser vulnerabilities (crashes, unbounded resource use, code execution via
  parser library bugs, stack exhaustion) in Python, JavaScript, TypeScript,
  JSON, YAML, TOML, nginx, OpenSSL, SSH, or Dockerfile analyzers.
- Path handling issues: reading files outside the scan root, exposing
  absolute host paths in output.
- Evidence sanitization failures: any way to leak private keys, certificates,
  passwords, tokens, Bearer credentials, or AWS credentials into a finding's
  `evidence` field.
- Non-deterministic output that could break consumers.
- Supply chain issues in dependencies we directly import.
- Backend authentication, authorization, and session handling.
- Upload pipeline issues: ZIP extraction, path traversal, zip bombs,
  symlink handling, size or file-count limit bypass.
- Cross-user or cross-project access: reading another user's projects,
  scans, findings, or assessments.
- Worker isolation issues: the background worker escaping its temporary
  extraction directory or executing uploaded code.

## Out of scope

These are bugs, not security issues — report via normal issues:

- False positives or false negatives in detection.
- Missing algorithms or languages.
- Incorrect line numbers in structured-config findings (best-effort by design).
- Confidence-level disagreements.
- Performance issues that don't rise to resource exhaustion.
- The scanner not declaring an application "quantum-safe" — it never does.

## Safe harbor

We will not pursue legal action against researchers who make a good-faith
effort to avoid privacy violations, data destruction, and service disruption;
only interact with accounts they own or have explicit permission for; report
privately; and give reasonable time before public disclosure.
