"""Deterministic file discovery under documented limits."""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

SKIP_DIR_NAMES: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".bzr",
        "node_modules",
        "bower_components",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        "dist",
        "build",
        ".next",
        ".nuxt",
        "target",
    }
)


@dataclass(frozen=True)
class DiscoveryLimits:
    max_files: int = 2000
    max_file_bytes: int = 5 * 1024 * 1024
    binary_sniff_bytes: int = 8192


def iter_candidate_files(root: Path, limits: DiscoveryLimits) -> Iterator[Path]:
    """Yield text-like files under ``root``, sorted, under the given limits.

    Filters applied here (so they are not counted as "skipped"):

    - symlinks
    - files above ``max_file_bytes``
    - files whose first ``binary_sniff_bytes`` contain a NUL byte
    - files inside known dependency / VCS / build directories
    """
    resolved_root = root.resolve()
    count = 0
    for dirpath, dirnames, filenames in os.walk(resolved_root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIR_NAMES)
        for name in sorted(filenames):
            if count >= limits.max_files:
                return
            path = Path(dirpath) / name
            if path.is_symlink():
                continue
            try:
                if path.stat().st_size > limits.max_file_bytes:
                    continue
            except OSError:
                continue
            if _looks_binary(path, limits.binary_sniff_bytes):
                continue
            count += 1
            yield path


def _looks_binary(path: Path, sniff_bytes: int) -> bool:
    try:
        with path.open("rb") as fh:
            return b"\x00" in fh.read(sniff_bytes)
    except OSError:
        return True
