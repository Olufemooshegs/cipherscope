"""Python crypto detection rules: ECC, Ed25519, AES, ChaCha20, HMAC, JWT."""

from cipherscope_scanner.models import AlgorithmFamily, Confidence, Operation
from cipherscope_scanner.rules.base import (
    Rule,
    canonical_name_kwarg_matcher,
    canonical_name_matcher,
)

_ASYM = AlgorithmFamily.asymmetric
_SYM = AlgorithmFamily.symmetric
_MAC = AlgorithmFamily.mac

PY_ECC_001 = Rule(
    rule_id="PY-ECC-001",
    rule_version="1",
    algorithm="ECC",
    algorithm_family=_ASYM,
    language="python",
    default_confidence=Confidence.high,
    matcher=canonical_name_matcher(
        {
            "cryptography.hazmat.primitives.asymmetric.ec.generate_private_key":
                Operation.key_generation,
            "cryptography.hazmat.primitives.asymmetric.ec.derive_private_key":
                Operation.key_generation,
            "Crypto.PublicKey.ECC.generate": Operation.key_generation,
            "Crypto.PublicKey.ECC.import_key": Operation.other,
            "ecdsa.SigningKey.generate": Operation.key_generation,
            "ecdsa.VerifyingKey.from_public_key": Operation.other,
        },
        Confidence.high,
    ),
)

PY_ED25519_001 = Rule(
    rule_id="PY-ED25519-001",
    rule_version="1",
    algorithm="Ed25519",
    algorithm_family=_ASYM,
    language="python",
    default_confidence=Confidence.high,
    matcher=canonical_name_matcher(
        {
            "cryptography.hazmat.primitives.asymmetric.ed25519.Ed25519PrivateKey.generate":
                Operation.key_generation,
            "cryptography.hazmat.primitives.asymmetric.ed25519.Ed25519PrivateKey.from_private_bytes":
                Operation.other,
            "nacl.signing.SigningKey": Operation.key_generation,
            "nacl.signing.SigningKey.generate": Operation.key_generation,
        },
        Confidence.high,
    ),
)

PY_AES_001 = Rule(
    rule_id="PY-AES-001",
    rule_version="1",
    algorithm="AES",
    algorithm_family=_SYM,
    language="python",
    default_confidence=Confidence.high,
    matcher=canonical_name_matcher(
        {
            "cryptography.hazmat.primitives.ciphers.algorithms.AES":
                Operation.encryption,
            "Crypto.Cipher.AES.new": Operation.encryption,
        },
        Confidence.high,
    ),
)

PY_CHACHA_001 = Rule(
    rule_id="PY-CHACHA-001",
    rule_version="1",
    algorithm="ChaCha20",
    algorithm_family=_SYM,
    language="python",
    default_confidence=Confidence.high,
    matcher=canonical_name_matcher(
        {
            "cryptography.hazmat.primitives.ciphers.algorithms.ChaCha20":
                Operation.encryption,
            "Crypto.Cipher.ChaCha20.new": Operation.encryption,
        },
        Confidence.high,
    ),
)

PY_HMAC_001 = Rule(
    rule_id="PY-HMAC-001",
    rule_version="1",
    algorithm="HMAC",
    algorithm_family=_MAC,
    language="python",
    default_confidence=Confidence.high,
    matcher=canonical_name_matcher(
        {
            "hmac.new": Operation.keyed_hash,
            "hmac.HMAC": Operation.keyed_hash,
            "cryptography.hazmat.primitives.hmac.HMAC": Operation.keyed_hash,
        },
        Confidence.high,
    ),
)

_JWT_ALGORITHMS: dict[str, tuple[str, AlgorithmFamily, Operation]] = {
    "RS256": ("RSA", _ASYM, Operation.token_signing),
    "RS384": ("RSA", _ASYM, Operation.token_signing),
    "RS512": ("RSA", _ASYM, Operation.token_signing),
    "ES256": ("ECDSA", _ASYM, Operation.token_signing),
    "ES384": ("ECDSA", _ASYM, Operation.token_signing),
    "ES512": ("ECDSA", _ASYM, Operation.token_signing),
    "EDDSA": ("EdDSA", _ASYM, Operation.token_signing),
    "HS256": ("HMAC", _MAC, Operation.token_signing),
    "HS384": ("HMAC", _MAC, Operation.token_signing),
    "HS512": ("HMAC", _MAC, Operation.token_signing),
}

PY_JWT_001 = Rule(
    rule_id="PY-JWT-001",
    rule_version="1",
    algorithm="JWT",
    algorithm_family=AlgorithmFamily.token,
    language="python",
    default_confidence=Confidence.high,
    matcher=canonical_name_kwarg_matcher(
        "jwt.encode", "algorithm", _JWT_ALGORITHMS, Confidence.high
    ),
)
