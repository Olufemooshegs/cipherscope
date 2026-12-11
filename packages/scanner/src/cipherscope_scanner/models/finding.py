"""Normalized finding model — contract v1.0 (see M1 spec §5)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class AlgorithmFamily(StrEnum):
    asymmetric = "asymmetric"
    symmetric = "symmetric"
    hash = "hash"
    mac = "mac"
    kex = "kex"
    signature = "signature"
    token = "token"
    transport = "transport"
    unknown = "unknown"


class Operation(StrEnum):
    digital_signature = "digital_signature"
    verification = "verification"
    key_establishment = "key_establishment"
    key_generation = "key_generation"
    encryption = "encryption"
    decryption = "decryption"
    hashing = "hashing"
    keyed_hash = "keyed_hash"
    token_signing = "token_signing"
    tls_config = "tls_config"
    ssh_config = "ssh_config"
    other = "other"


class Confidence(StrEnum):
    high = "high"
    medium = "medium"
    low = "low"


class DetectionMethod(StrEnum):
    ast = "ast"
    syntax_parse = "syntax_parse"
    config_parse = "config_parse"
    text_rule = "text_rule"


class Finding(BaseModel):
    """A single normalized cryptographic detection."""

    model_config = ConfigDict(frozen=True)

    rule_id: str
    rule_version: str = "1"
    algorithm: str
    algorithm_family: AlgorithmFamily
    operation: Operation
    file_path: str = Field(description="Relative to scan root, POSIX separators.")
    line_number: int
    column: int = 0
    language: str
    confidence: Confidence
    evidence: str = Field(description="Sanitized excerpt. No secrets.")
    detection_method: DetectionMethod
