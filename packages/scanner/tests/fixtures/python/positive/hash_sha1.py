"""Positive: SHA-1 via hashlib and pycryptodome."""
import hashlib
from Crypto.Hash import SHA1

h1 = hashlib.sha1(b"data")
h2 = SHA1.new(b"data")
