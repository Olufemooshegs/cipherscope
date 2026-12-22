# CipherScope

**Know your cryptography. Prepare for what's next.**

CipherScope is a developer-focused platform for cryptographic discovery and
post-quantum readiness. It helps engineering teams understand how cryptography
is used across their software, identify mechanisms vulnerable to future
quantum attacks, and plan migration to post-quantum cryptography (PQC).

## Status

| Milestone | Component | Status |
|---|---|---|
| M1 | Cryptographic Scanner Engine | Complete |
| M2 | PQC Assessment Engine | Complete |
| M3 | Backend Platform | Complete |
| M4 | Benchmark Engine | Complete |
| M5 | Frontend Platform | Complete |
| M6 | Production Readiness | Complete |

## What's here today

- **`packages/scanner`** — Python (AST) + JS/TS (tree-sitter) + config discovery engine
- **`packages/assessment`** — PQC classification and NIST recommendations
- **`backend`** — FastAPI + PostgreSQL + async worker; JWT auth, projects, uploads, scans, benchmarks, reports (JSON + PDF)
- **`apps/web`** — Next.js + Tailwind frontend; auth, projects, uploads, scan results, benchmarks, reports with PDF download
- **`packages/crypto_bench`** — OpenSSL/cryptography benchmark engine (standalone CLI + wired into backend API + frontend)

## Documentation

- [docs/architecture.md](docs/architecture.md) — component overview and data flow
- [docs/deployment.md](docs/deployment.md) — full-stack deployment guide
- [docs/operations.md](docs/operations.md) — logs, health checks, backups, troubleshooting
- [docs/scanner-rules.md](docs/scanner-rules.md) — detection rules catalog
- [docs/assessment-methodology.md](docs/assessment-methodology.md) — classification and priority rules
- [docs/decisions/](docs/decisions/) — architecture decision records
- [CHANGELOG.md](CHANGELOG.md) — milestone history
- [specs/](specs/) — master spec + milestone specs and acceptance

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Security

See [SECURITY.md](SECURITY.md) for vulnerability disclosure.

## License

MIT — see [LICENSE](LICENSE).