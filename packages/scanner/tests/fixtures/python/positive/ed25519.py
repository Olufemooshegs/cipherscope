"""Positive: Ed25519 key generation."""
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from nacl.signing import SigningKey

key1 = Ed25519PrivateKey.generate()
key2 = SigningKey.generate()
