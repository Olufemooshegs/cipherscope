"""PY-RSA-001: RSA detection for Python source via AST canonical-name matching."""

from __future__ import annotations

from cipherscope_scanner.models import AlgorithmFamily, Confidence, Operation
from cipherscope_scanner.rules.base import Rule, canonical_name_matcher

_RSA_CALL_TABLE: dict[str, Operation] = {
    # cryptography.io (pyca/cryptography)
    "cryptography.hazmat.primitives.asymmetric.rsa.generate_private_key":
        Operation.key_generation,
    # PyCryptodome
    "Crypto.PublicKey.RSA.generate": Operation.key_generation,
    "Crypto.PublicKey.RSA.import_key": Operation.other,
    # pyrsa (pure-Python RSA package)
    "rsa.newkeys": Operation.key_generation,
    "rsa.sign": Operation.digital_signature,
    "rsa.verify": Operation.verification,
    "rsa.encrypt": Operation.encryption,
    "rsa.decrypt": Operation.decryption,
}

PY_RSA_001 = Rule(
    rule_id="PY-RSA-001",
    rule_version="1",
    algorithm="RSA",
    algorithm_family=AlgorithmFamily.asymmetric,
    language="python",
    default_confidence=Confidence.high,
    matcher=canonical_name_matcher(_RSA_CALL_TABLE, Confidence.high),
)
