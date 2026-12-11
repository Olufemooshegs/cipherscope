"""cipherscope-scan: minimal command-line entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cipherscope_scanner.engine.scanner import Scanner

_CONFIDENCE_ORDER = {"low": 1, "medium": 2, "high": 3}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cipherscope-scan",
        description="Scan a directory for cryptographic usage.",
    )
    parser.add_argument("path", type=Path, help="Directory to scan.")
    parser.add_argument("--scan-id", default="scan_cli")
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument(
        "--fail-on",
        choices=["none", "low", "medium", "high"],
        default="none",
        help="Exit 1 if any finding has confidence at or above this level.",
    )
    args = parser.parse_args(argv)

    scanner = Scanner(scan_id=args.scan_id)
    result = scanner.scan_path(args.path)
    payload = result.to_json()

    if args.json_out is not None:
        args.json_out.write_text(payload, encoding="utf-8")
        print(f"Wrote {args.json_out}", file=sys.stderr)
    else:
        print(payload)

    if args.fail_on != "none":
        threshold = _CONFIDENCE_ORDER[args.fail_on]
        if any(_CONFIDENCE_ORDER[f.confidence.value] >= threshold for f in result.findings):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
