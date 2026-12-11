"""Positive: MD5 via hashlib and pycryptodome."""
import hashlib
from Crypto.Hash import MD5

h1 = hashlib.md5(b"data")
h2 = MD5.new(b"data")
