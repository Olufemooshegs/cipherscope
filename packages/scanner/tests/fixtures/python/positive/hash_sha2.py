"""Positive: SHA-256/384/512 via hashlib."""
import hashlib

h256 = hashlib.sha256(b"data")
h384 = hashlib.sha384(b"data")
h512 = hashlib.sha512(b"data")
