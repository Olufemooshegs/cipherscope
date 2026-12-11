"""End-to-end: JS/TS findings flow through the Scanner."""

from __future__ import annotations

from pathlib import Path

from cipherscope_scanner import Scanner


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_scanner_picks_up_js_and_ts(tmp_path: Path) -> None:
    _write(
        tmp_path / "app" / "sign.js",
        "const crypto = require('crypto');\n"
        "crypto.generateKeyPairSync('rsa', { modulusLength: 2048 });\n",
    )
    _write(
        tmp_path / "app" / "hash.ts",
        "import { createHash } from 'crypto';\n"
        "createHash('md5').update('x').digest('hex');\n",
    )
    result = Scanner(scan_id="scan_jsts").scan_path(tmp_path)
    assert result.summary.total_files == 2
    assert result.summary.analyzed_files == 2
    assert result.summary.skipped_files == 0
    rules = sorted(f.rule_id for f in result.findings)
    assert rules == ["JS-HASH-001", "JS-RSA-001"]
    languages = sorted(f.language for f in result.findings)
    assert languages == ["javascript", "typescript"]
