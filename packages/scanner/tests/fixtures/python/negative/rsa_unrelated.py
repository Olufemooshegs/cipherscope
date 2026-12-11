"""Negative: identifiers that mention 'rsa' but are not RSA crypto."""

import os

RSA_PATH = os.environ.get("RSA_PATH", "")


def process_rsa(path: str) -> str:
    return path.strip()


result = process_rsa(RSA_PATH)
