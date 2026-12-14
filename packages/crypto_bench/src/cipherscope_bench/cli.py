"""CLI entry point for cipherscope-bench."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cipherscope_bench.benchmark import benchmark_all, results_to_payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cipherscope-bench",
        description="Benchmark conventional and post-quantum cryptography.",
    )
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args(argv)

    results = benchmark_all(iterations=args.iterations)
    payload = results_to_payload(results)

    if args.pretty:
        text = json.dumps(payload, indent=2, sort_keys=False)
    else:
        text = json.dumps(payload, separators=(",", ":"))

    if args.json_out is not None:
        args.json_out.write_text(text, encoding="utf-8")
        print(f"Wrote {args.json_out}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
