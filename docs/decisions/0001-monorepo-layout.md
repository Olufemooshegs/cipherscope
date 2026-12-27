# ADR 0001 — Monorepo with Independent Python Packages

**Status:** Accepted
**Date:** 2026-12-12
**Context:** M1 (Scanner), later M2 (Assessment), M4 (Benchmark)

## Context

CipherScope has three independently useful Python packages — `scanner`,
`assessment`, and `crypto_bench` — plus a backend service and a frontend
application. Each package needs its own test suite and quality gates. The
scanner is explicitly required to be usable without FastAPI, PostgreSQL, or
any M3+ component (master spec §7.4).

The question was how to organise the repository:

1. **One repo, one Python package** — everything in a single installable
   distribution.
2. **One repo, multiple Python packages** — a monorepo where each package
   has its own `pyproject.toml` and can be installed independently.
3. **Multiple repositories** — one per package, plus one for the backend and
   frontend.

## Decision

**Option 2: a monorepo with independent Python packages.**

Layout:

```text
cipherscope/
├── packages/
│ ├── scanner/ pyproject.toml, src/cipherscope_scanner, tests/
│ ├── assessment/ pyproject.toml, src/cipherscope_assessment, tests/
│ └── crypto_bench/ pyproject.toml, src/cipherscope_bench, tests/
├── backend/ pyproject.toml, app/, alembic/, tests/
├── apps/web/ package.json, src/, tests/
├── specs/ master spec + per-milestone specs
├── docs/ architecture, operations, decisions, scanner rules
└── .github/workflows/ per-package CI jobs
```

Each package is installed with an editable install from its own directory:

```bash
cd packages/scanner && pip install -e ".[dev]"
cd packages/assessment && pip install -e ../scanner && pip install -e ".[dev]"
cd backend && pip install -e ../packages/scanner ../packages/assessment
```

The backend depends on the scanner and assessment via local editable paths,
not via PyPI.

## Consequences

### Positive

The scanner can be built, tested, and distributed on its own — matches
master spec §7.4's requirement for independent installability.

Each package has its own pyproject.toml, so each has its own dependency
set. The scanner does not pull in FastAPI; the assessment does not pull in
tree-sitter (it only imports the Finding model).

CI can run per-package jobs in parallel — a scanner lint failure does not
block seeing that the backend passes its tests.

Cross-package integration is easy: the backend edits the scanner in the
same repo without switching branches or publishing a pre-release.

### Negative

pip install from the repo root is not a single command; each package
has its own venv. This is documented in README.md and CONTRIBUTING.md.

Local editable installs mean the backend's environment must be recreated
if the scanner's pyproject.toml changes (for example, a new dependency).

The boundary between "package" and "package" is convention, not enforced
by tooling. A stray import from cipherscope_assessment into
cipherscope_scanner would work locally. Reviews must catch this.

## Alternatives considered

### Option 1: one Python package

Simpler installs but blurs boundaries. The scanner would gain FastAPI and
SQLAlchemy as dependencies the moment the backend existed, violating master
spec §7.4. Rejected.

### Option 3: separate repositories

Cleaner boundaries but heavy for a solo developer. Cross-package changes
(scanner contract updates consumed by assessment) require coordinated
releases across repos. Publishing to PyPI or a private index would be
required for the backend to install the scanner. Rejected for MVP.

If any package grows enough to be versioned independently by external
consumers, it can be extracted into its own repository later — the editable
install boundary makes that a mechanical move.

## References

- `specs/000-master-spec/spec.md` §7.3, §7.4
- `specs/001-scanner-engine/spec.md` §2
- `CONTRIBUTING.md` — development setup per package
