# Contributing to CipherScope

Thanks for considering a contribution. External contributions — bug reports,
detection rules, documentation fixes, and tests — are welcome.

By participating, you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

## Development setup

Prerequisites: Python 3.11+ and git. No C/C++ toolchain needed — all
dependencies ship wheels.

```bash
git clone https://github.com/Olufemooshegs/cipherscope.git
cd cipherscope/packages/scanner
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
mypy src
```

All four commands must pass before you open a PR.

## Quality gates

- `ruff check .` — zero warnings.
- `mypy src` — strict mode, no errors.
- `pytest` — all tests pass.
- New code paths require tests.
- Detection rules must produce deterministic output.

## Adding a detection rule

Every new rule requires **all** of:

1. Rule implementation under
   `packages/scanner/src/cipherscope_scanner/rules/`.
2. Positive fixture under `tests/fixtures/<language>/positive/`.
3. Negative fixture under `tests/fixtures/<language>/negative/`.
4. Multi-occurrence fixture if the rule fires more than once per file.
5. Test in `tests/test_<language>_<family>.py` asserting exact count,
   `rule_id`, `algorithm`, `algorithm_family`, `operation`, `confidence`,
   line, column, and evidence shape.
6. Catalog entry in `docs/scanner-rules.md`.

Rules must be canonical-name based for Python and JS/TS. Regex is only
acceptable for text-rule files (nginx, OpenSSL, SSH, Dockerfile) where no
canonical parser exists.

## Pull request process

1. Open an issue first for large changes.
2. Fork, branch, commit, push.
3. Open PR against `main`.
4. Ensure CI passes.
5. PR description covers: what, why, which spec section it maps to, and any
   new limitations introduced.
6. Maintainer review and merge.

Small PRs merge faster. Keep one milestone per PR.

## Bug reports and feature requests

Open a GitHub issue.

- **For bugs:** reproduction steps, expected vs actual behavior, environment
  (`python3 --version`, `pip show cipherscope-scanner`).
- **For features:** the use case, which milestone it belongs to, and why the
  current implementation doesn't cover it.

## Commit messages

[Conventional Commits](https://www.conventionalcommits.org/):

```
feat(scanner): add JS-EDDSA-002 for Ed448 verification
fix(scanner): correct column offset for tree-sitter nodes
docs(specs): clarify M2 migration priority model
```

Scopes: `scanner`, `assessment`, `backend`, `bench`, `web`, `specs`, `docs`,
`ci`, `repo`.

## Project principles

From master spec §16:

- Correctness over feature count.
- Explicit evidence for every finding.
- Separation of responsibilities.
- Secure by design.
- Reproducibility.
- Explainability.
- Incremental development.
- Learn while building.

If a contribution conflicts with a principle, the principle wins.
