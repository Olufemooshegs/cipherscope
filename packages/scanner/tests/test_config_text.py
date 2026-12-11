"""Tests for nginx/openssl/ssh text-based config analyzers."""

from __future__ import annotations

from pathlib import Path

from cipherscope_scanner.analyzers import (
    NginxAnalyzer,
    OpenSSLConfigAnalyzer,
    SSHConfigAnalyzer,
)

FIXTURES = Path(__file__).parent / "fixtures" / "config"


def _analyze(analyzer, relative: str) -> list:
    src = (FIXTURES / relative).read_text(encoding="utf-8")
    return analyzer.analyze(relative, src)


def test_nginx_weak_conf() -> None:
    findings = _analyze(NginxAnalyzer(), "nginx/weak.conf")
    rules = [f.rule_id for f in findings]
    assert "CFG-TLS-001" in rules
    assert rules.count("CFG-TLS-002") >= 1
    tls = next(f for f in findings if f.rule_id == "CFG-TLS-001")
    assert tls.language == "nginx"
    assert tls.line_number == 3
    ciphers = [f for f in findings if f.rule_id == "CFG-TLS-002"]
    assert {f.algorithm for f in ciphers} == {"RSA", "ECDH"}


def test_nginx_strong_conf_clean() -> None:
    assert _analyze(NginxAnalyzer(), "nginx/strong.conf") == []


def test_openssl_weak_cnf() -> None:
    findings = _analyze(OpenSSLConfigAnalyzer(), "openssl/weak.cnf")
    rules = sorted(f.rule_id for f in findings)
    assert "CFG-OPENSSL-001" in rules
    assert "CFG-TLS-001" in rules
    assert all(f.language == "openssl" for f in findings)


def test_ssh_weak_config() -> None:
    findings = _analyze(SSHConfigAnalyzer(), "ssh/sshd_config_weak")
    algorithms = {f.algorithm for f in findings}
    assert {"RSA", "ECDSA", "Ed25519", "DH", "ECDH"}.issubset(algorithms)
    assert all(f.rule_id == "CFG-SSH-001" for f in findings)
    assert all(f.language == "ssh" for f in findings)
