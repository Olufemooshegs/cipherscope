"""Positive: ECC key generation across multiple libraries."""
from cryptography.hazmat.primitives.asymmetric import ec
from Crypto.PublicKey import ECC
import ecdsa

key1 = ec.generate_private_key(ec.SECP256R1())
key2 = ECC.generate(curve='P-256')
sk = ecdsa.SigningKey.generate(curve=ecdsa.NIST256p)
