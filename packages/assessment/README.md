# cipherscope-assessment

PQC assessment and recommendation engine for CipherScope.

Consumes normalized scanner findings (M1 contract v1.0) and produces
post-quantum assessments and NIST-aligned migration recommendations. Does
**not** access files, parse source, or depend on scanner runtime — it imports
only the `Finding` model from `cipherscope-scanner`.

## Install

The scanner must be installed first — `cipherscope-assessment` declares
`cipherscope-scanner>=0.1.0` as a runtime dependency, and the scanner is not
published to PyPI, so it must be installed as an editable package from the
monorepo.

```bash
cd packages/assessment
python3 -m venv .venv
source .venv/bin/activate
pip install -e ../scanner    # required first
pip install -e ".[dev]"
pytest
```

## Usage

```python
from cipherscope_scanner import Scanner
from cipherscope_assessment import Assessor

scanner = Scanner(scan_id="scan_demo")
result = scanner.scan_path("/path/to/project")

assessor = Assessor()
assessments = [assessor.assess(f) for f in result.findings]
```

## What it produces

For each Finding, one Assessment with:

classification (quantum_vulnerable, quantum_weakened,
classically_broken, quantum_resistant, unknown)

priority (critical, high, medium, low, informational)

assessment confidence (high, medium, low)

explanation traceable to rules

references to NIST standards

structured limitation codes (never prose)

zero or more Recommendation objects

See specs/002-pqc-assessment/spec.md for the full contract.
