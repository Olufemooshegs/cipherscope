"""Tests for language_for dispatch logic."""

from __future__ import annotations

from pathlib import Path

import pytest

from cipherscope_scanner.engine.language import language_for


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("app.py", "python"),
        ("main.ts", "typescript"),
        ("cli.js", "javascript"),
        ("config.json", "json"),
        ("values.yaml", "yaml"),
        ("pyproject.toml", "toml"),
        ("Dockerfile", "dockerfile"),
        ("Dockerfile.dev", "dockerfile"),
        ("nginx.conf", "nginx"),
        ("site.conf", "nginx"),
        ("openssl.cnf", "openssl"),
        ("sshd_config", "ssh"),
        ("ssh_config", "ssh"),
        ("README.md", None),
        ("blob.bin", None),
    ],
)
def test_language_dispatch(name: str, expected: str | None) -> None:
    assert language_for(Path(name)) == expected
