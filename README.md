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
| M2 | PQC Assessment Engine | Complete |
| M3 | Backend Platform | Complete |
| M4 | Benchmark Engine | Complete |
| M5 | Frontend Platform | Complete |
| M6 | Production Readiness | Next |

The master specification and per-milestone specs live in [`specs/`](specs/).

## What's here today

- **`packages/scanner`** — Independently installable cryptographic discovery
  engine. Analyzes Python (AST), JavaScript & TypeScript (tree-sitter),
  JSON/YAML/TOML, nginx, OpenSSL, SSH, and Dockerfile configurations. Emits a
  versioned, deterministic JSON contract with sanitized evidence and confidence
  levels.
- **`packages/assessment`** — PQC assessment and NIST recommendation engine.
  Consumes scanner findings and classifies mechanisms as `quantum_vulnerable`,
  `quantum_weakened`, `classically_broken`, or `unknown`, with structured
  limitation codes and migration recommendations.
- **`backend`** — FastAPI + PostgreSQL + async SQLAlchemy backend. JWT auth,
  project management, safe ZIP upload pipeline, and background scan worker that
  integrates M1 and M2.
- **`apps/web`** — Next.js + Tailwind frontend. Register/login, project
  management, ZIP upload, scan history, and cryptographic findings view.
- **`packages/crypto_bench`** — Benchmark engine using OpenSSL / `cryptography`
  to compare classical (RSA, ECDSA, X25519) and post-quantum (ML-KEM, ML-DSA)
  latency and key/signature sizes.

## Quick start

Full stack (requires Docker, Python 3.11+, Node 20+):

```bash
# 1. Database
docker compose up -d

# 2. Backend API
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -e ../packages/scanner ../packages/assessment
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --port 8000

# 3. Worker (in another terminal)
cd backend && source .venv/bin/activate
python -m app.workers.scanner_worker

# 4. Frontend (in another terminal)
cd apps/web && npm install && npm run dev
Or run the scanner standalone:

bash
cd packages/scanner
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
cipherscope-scan /path/to/project --json-out findings.json
Project structure
text
.
├── apps/web/                  # Next.js frontend
├── backend/                   # FastAPI backend + PostgreSQL + worker
├── packages/
│   ├── scanner/               # M1: discovery engine
│   ├── assessment/            # M2: PQC assessment engine
│   └── crypto_bench/          # M4: cryptographic benchmarks
├── docs/                      # Scanner rules, assessment methodology
├── specs/                     # Master spec + per-milestone specs
└── docker-compose.yml         # PostgreSQL service
What CipherScope is
A cryptographic inventory platform.

A static cryptographic discovery tool.

A post-quantum readiness assessment platform.

A cryptographic benchmarking environment.

A migration planning and reporting tool.

What CipherScope is not
A penetration testing platform.

A general-purpose vulnerability scanner.

A replacement for a professional security audit.

A guarantee that an application is quantum-safe.

An automated cryptographic migration system.

A tool that requires access to a quantum computer.

Development approach
Solo, learning-driven, incremental. Every milestone ships with a written
specification, automated tests, a security review, and an acceptance test.

Contributing
See CONTRIBUTING.md and CODE_OF_CONDUCT.md.

Security
See SECURITY.md for vulnerability disclosure.

License
MIT — see LICENSE.
