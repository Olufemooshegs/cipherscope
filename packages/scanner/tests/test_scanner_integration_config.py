"""End-to-end: config findings flow through the Scanner."""

from __future__ import annotations

from pathlib import Path

from cipherscope_scanner import Scanner


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_scanner_emits_config_findings(tmp_path: Path) -> None:
    _write(
        tmp_path / "nginx" / "nginx.conf",
        "server {\n  listen 443 ssl;\n  ssl_protocols TLSv1 TLSv1.2;\n}\n",
    )
    _write(
        tmp_path / "app" / "config.yaml",
        "tls:\n  min_version: '1.0'\n",
    )
    _write(
        tmp_path / "sshd_config",
        "HostKeyAlgorithms ssh-rsa,ssh-ed25519\n",
    )
    _write(tmp_path / "app" / "auth.py", "import hashlib\nhashlib.md5(b'x')\n")

    result = Scanner(scan_id="scan_cfg").scan_path(tmp_path)

    assert result.summary.total_files == 4
    assert result.summary.analyzed_files == 4
    assert result.summary.skipped_files == 0

    rules = sorted({f.rule_id for f in result.findings})
    assert rules == ["CFG-SSH-001", "CFG-TLS-001", "PY-HASH-001"]
    languages = sorted({f.language for f in result.findings})
    assert languages == ["nginx", "python", "ssh", "yaml"]
