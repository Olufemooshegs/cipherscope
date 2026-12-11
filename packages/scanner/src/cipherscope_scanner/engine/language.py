"""Map file paths to a scanner language identifier.

Dispatch rules (documented limitation): nginx/openssl/ssh configs are
identified by filename and extension conventions only. Files with a
`.conf` extension are treated as nginx; `.cnf` as openssl; and the fixed
names `sshd_config` / `ssh_config` as ssh.
"""

from __future__ import annotations

from pathlib import Path

LANGUAGE_BY_EXTENSION: dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
}

LANGUAGE_BY_FILENAME: dict[str, str] = {
    "dockerfile": "dockerfile",
    "sshd_config": "ssh",
    "ssh_config": "ssh",
}


def language_for(path: Path) -> str | None:
    lower_name = path.name.lower()
    if lower_name in LANGUAGE_BY_FILENAME:
        return LANGUAGE_BY_FILENAME[lower_name]
    if lower_name.startswith("dockerfile."):
        return "dockerfile"
    suffix = path.suffix.lower()
    if suffix in {".cnf"}:
        return "openssl"
    if suffix in {".conf"}:
        return "nginx"
    return LANGUAGE_BY_EXTENSION.get(suffix)
