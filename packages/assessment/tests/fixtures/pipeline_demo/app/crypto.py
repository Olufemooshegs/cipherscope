"""Demo: AES encryption + HMAC."""
import hmac
from cryptography.hazmat.primitives.ciphers import algorithms

cipher = algorithms.AES(b"0123456789abcdef")
mac = hmac.new(b"key", b"msg", "sha256")
