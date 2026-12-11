# CipherScope

**Know your cryptography. Prepare for what's next.**

CipherScope is a developer-focused platform for cryptographic discovery and
post-quantum readiness. It helps engineering teams understand how
cryptography is used across their software, identify mechanisms vulnerable to
future quantum attacks, and plan migration to post-quantum cryptography (PQC).

## Status

| Milestone | Component | Status |
|---|---|---|
| M1 | Cryptographic Scanner Engine | Complete |
| M2 | PQC Assessment Engine | Next |
| M3 | Backend Platform | Planned |
| M4 | Benchmark Engine | Planned |
| M5 | Frontend Platform | Planned |
| M6 | Production Readiness | Planned |

The master specification and per-milestone specs live in [`specs/`](specs/).

## What's here today

`packages/scanner/` — an independently installable scanner that discovers
cryptographic usage across:

- **Source code:** Python (AST), JavaScript & TypeScript (tree-sitter)
- **Structured configs:** JSON, YAML, TOML
- **Infrastructure configs:** nginx, OpenSSL, SSH, Dockerfile

It emits a versioned, deterministic JSON contract with sanitized evidence and
confidence levels.

See [`packages/scanner/README.md`](packages/scanner/README.md) for install
and usage.

## Quick start

```bash
cd packages/scanner
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Scan any project:

```bash
cipherscope-scan /path/to/project --json-out findings.json
```

## What CipherScope is

- A cryptographic inventory platform.
- A static cryptographic discovery tool.
- A post-quantum readiness assessment platform.
- A cryptographic benchmarking environment.
- A migration planning and reporting tool.

## What CipherScope is not

- A penetration testing platform.
- A general-purpose vulnerability scanner.
- A replacement for a professional security audit.
- A guarantee that an application is quantum-safe.
- An automated cryptographic migration system.
- A tool that requires access to a quantum computer.

## Development approach

Solo, learning-driven, incremental. Every milestone ships with a written
specification, automated tests, a security review, and an acceptance test.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

## Security

See [`SECURITY.md`](SECURITY.md) for vulnerability disclosure.

## License

MIT — see [`LICENSE`](LICENSE).
