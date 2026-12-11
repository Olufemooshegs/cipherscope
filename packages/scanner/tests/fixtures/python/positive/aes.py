"""Positive: AES usage."""
from cryptography.hazmat.primitives.ciphers import algorithms
from Crypto.Cipher import AES

algo = algorithms.AES(b'0123456789abcdef')
cipher = AES.new(b'0123456789abcdef', AES.MODE_GCM)
