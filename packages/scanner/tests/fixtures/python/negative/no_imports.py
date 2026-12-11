"""Negative: rsa-like call with no RSA import; should not be flagged."""

rsa.generate_private_key(public_exponent=65537, key_size=2048)
