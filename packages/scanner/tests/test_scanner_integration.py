"""End-to-end tests for the Scanner orchestrator."""

from __future__ import annotations

from pathlib import Path

import pytest

from cipherscope_scanner import Scanner


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_scanner_end_to_end(tmp_path: Path) -> None:
    _write(
        tmp_path / "src" / "auth.py",
        "from cryptography.hazmat.primitives.asymmetric import rsa\n"
        "key = rsa.generate_private_key(public_exponent=65537, key_size=2048)\n",
    )
    _write(tmp_path / "src" / "hash.py", "import hashlib\nh = hashlib.md5(b'x')\n")
    _write(tmp_path / "README.md", "# project\n")
    _write(tmp_path / "src" / "broken.py", "def broken(:\n    pass\n")
    (tmp_path / "src" / "blob.bin").write_bytes(b"\x00\x01\x02hello")

    result = Scanner(scan_id="scan_test").scan_path(tmp_path)

    # blob.bin filtered out at discovery; README.md has no analyzer;
    # broken.py fails to parse -> skipped. auth.py + hash.py analyzed.
    assert result.summary.total_files == 4
    assert result.summary.analyzed_files == 2
    assert result.summary.skipped_files == 2
    assert result.summary.total_findings == 2
    assert (
        result.summary.total_files
        == result.summary.analyzed_files + result.summary.skipped_files
    )

    rules = sorted({f.rule_id for f in result.findings})
    assert rules == ["PY-HASH-001", "PY-RSA-001"]

    paths = [f.file_path for f in result.findings]
    assert paths == sorted(paths)


def test_scanner_output_is_deterministic(tmp_path: Path) -> None:
    _write(tmp_path / "b.py", "import hashlib\nhashlib.md5(b'x')\n")
    _write(tmp_path / "a.py", "import hashlib\nhashlib.sha1(b'x')\n")

    s = Scanner(scan_id="scan_x")
    r1 = s.scan_path(tmp_path).to_json()
    r2 = s.scan_path(tmp_path).to_json()
    assert r1 == r2


def test_scanner_rejects_missing_root(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Scanner(scan_id="s").scan_path(tmp_path / "missing")


def test_scanner_handles_empty_directory(tmp_path: Path) -> None:
    result = Scanner(scan_id="s").scan_path(tmp_path)
    assert result.summary.total_files == 0
    assert result.summary.analyzed_files == 0
    assert result.summary.skipped_files == 0
    assert result.findings == []


def test_scanner_schema_version_is_stable(tmp_path: Path) -> None:
    result = Scanner(scan_id="s").scan_path(tmp_path)
    assert result.schema_version == "1.0"
    assert result.to_dict()["schema_version"] == "1.0"
