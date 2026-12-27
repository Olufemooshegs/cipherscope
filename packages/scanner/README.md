# cipherscope-scanner

Independently usable cryptographic discovery engine for CipherScope.

## Install (dev)

```bash
cd packages/scanner
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

```python
from cipherscope_scanner import Scanner

scanner = Scanner(scan_id="scan_demo")
result = scanner.scan_path("./example_project")
print(result.to_json())
```

See specs/001-scanner-engine/spec.md for the full contract.
