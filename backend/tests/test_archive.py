"""Tests for safe ZIP extraction (CSP-01 regression, CSP-03 partial)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest
from fastapi import HTTPException

from app.services.archive import safe_extract


def _zip(path: Path, entries: dict[str, bytes]) -> None:
    """Build a ZIP. Names ending in '/' become directory entries."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)


def test_extract_flat_file(tmp_path: Path) -> None:
    src = tmp_path / "flat.zip"
    dst = tmp_path / "out"
    dst.mkdir()
    _zip(src, {"test.py": b"print('hi')\n"})
    safe_extract(src, dst)
    assert (dst / "test.py").read_bytes() == b"print('hi')\n"


def test_extract_with_explicit_directory_entries(tmp_path: Path) -> None:
    """CSP-01 regression: ZIPs with explicit dir entries must extract."""
    src = tmp_path / "nested.zip"
    dst = tmp_path / "out"
    dst.mkdir()
    _zip(
        src,
        {
            "my-project/": b"",
            "my-project/src/": b"",
            "my-project/src/main.py": b"import hashlib\nhashlib.md5(b'x')\n",
            "my-project/requirements.txt": b"requests\n",
        },
    )
    safe_extract(src, dst)
    assert (dst / "my-project" / "src" / "main.py").read_bytes() == (
        b"import hashlib\nhashlib.md5(b'x')\n"
    )
    assert (dst / "my-project" / "requirements.txt").read_bytes() == b"requests\n"


def test_extract_mixed_files_and_dirs(tmp_path: Path) -> None:
    src = tmp_path / "mixed.zip"
    dst = tmp_path / "out"
    dst.mkdir()
    _zip(
        src,
        {
            "top.py": b"x",
            "pkg/": b"",
            "pkg/__init__.py": b"",
            "pkg/sub/": b"",
            "pkg/sub/mod.py": b"y",
        },
    )
    safe_extract(src, dst)
    assert (dst / "top.py").exists()
    assert (dst / "pkg" / "__init__.py").exists()
    assert (dst / "pkg" / "sub" / "mod.py").exists()


def test_path_traversal_rejected(tmp_path: Path) -> None:
    src = tmp_path / "evil.zip"
    dst = tmp_path / "out"
    dst.mkdir()
    _zip(src, {"../escaped.txt": b"boom"})
    with pytest.raises(HTTPException) as exc:
        safe_extract(src, dst)
    assert exc.value.status_code == 400
    assert not (tmp_path / "escaped.txt").exists()


def test_bad_zipfile_raises(tmp_path: Path) -> None:
    src = tmp_path / "not-a-zip.zip"
    src.write_bytes(b"this is not a zip file")
    dst = tmp_path / "out"
    dst.mkdir()
    with pytest.raises(HTTPException) as exc:
        safe_extract(src, dst)
    assert exc.value.status_code == 400


def test_symlink_rejected(tmp_path: Path) -> None:
    src = tmp_path / "symlink.zip"
    dst = tmp_path / "out"
    dst.mkdir()
    with zipfile.ZipFile(src, "w") as zf:
        info = zipfile.ZipInfo("link")
        info.external_attr = 0o120777 << 16  # S_IFLNK mode bits
        zf.writestr(info, b"/etc/passwd")
    with pytest.raises(HTTPException) as exc:
        safe_extract(src, dst)
    assert "Symlink" in str(exc.value.detail)



def test_oversize_declared_content_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """CSP-03: oversized declared content is rejected (monkeypatched limit)."""
    from app.services import archive

    monkeypatch.setattr(archive, "MAX_EXTRACTED_SIZE", 100)  # 100 bytes

    src = tmp_path / "big.zip"
    dst = tmp_path / "out"
    dst.mkdir()
    _zip(src, {"big.txt": b"x" * 500})  # 500 bytes > 100

    with pytest.raises(HTTPException) as exc:
        archive.safe_extract(src, dst)
    assert exc.value.status_code == 413