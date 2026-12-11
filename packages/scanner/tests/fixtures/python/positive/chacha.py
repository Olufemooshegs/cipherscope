"""Positive: ChaCha20 usage."""
from cryptography.hazmat.primitives.ciphers import algorithms
from Crypto.Cipher import ChaCha20

algo = algorithms.ChaCha20(b'0' * 32, b'0' * 16)
cipher = ChaCha20.new(key=b'0' * 32)
