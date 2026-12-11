"""Positive: multiple import styles and call shapes for RSA."""
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.rsa import generate_private_key as gen_key
from Crypto.PublicKey import RSA
import rsa as pyrsa

# Style 1: module import
key1 = rsa.generate_private_key(public_exponent=65537, key_size=2048)

# Style 2: aliased import
key2 = gen_key(public_exponent=65537, key_size=3072)

# Style 3: pycryptodome
key3 = RSA.generate(2048)

# Style 4: pyrsa pure-python
pub, priv = pyrsa.newkeys(2048)
