"""Positive: HMAC via stdlib and pyca/cryptography."""
import hmac
from cryptography.hazmat.primitives import hmac as crypto_hmac

h1 = hmac.new(b'key', b'msg', 'sha256')
h2 = crypto_hmac.HMAC(b'key', 'sha256')
