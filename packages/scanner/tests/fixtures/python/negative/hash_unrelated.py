"""Negative: identifiers that mention hash names but are not hash APIs."""


def md5_path(p: str) -> str:
    return p


def sha1_path(p: str) -> str:
    return p


md5_path("x")
sha1_path("y")
