"""Safe ZIP archive extraction service."""

from __future__ import annotations

import zipfile
from pathlib import Path

from fastapi import HTTPException, status

MAX_UPLOAD_SIZE = 50 * 1024 * 1024  # 50 MB
MAX_EXTRACTED_SIZE = 200 * 1024 * 1024  # 200 MB
MAX_FILES = 5000
_STREAM_CHUNK = 64 * 1024  # 64 KB


def safe_extract(zip_path: Path, extract_to: Path) -> None:
    """Safely extract a ZIP file, mitigating zip bombs and path traversal.

    - Directory entries are created, not written as files, so archives from
      standard tools (macOS Compress, `zip -r`, GitHub downloads) extract
      successfully.
    - The declared uncompressed size is checked as a fast pre-filter, and
      actual decompressed bytes are counted while streaming, independent of
      the metadata in the archive.
    """
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            infos = zf.infolist()

            if sum(info.file_size for info in infos) > MAX_EXTRACTED_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Archive uncompressed size exceeds the 200MB limit.",
                )

            if len(infos) > MAX_FILES:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Archive contains more than {MAX_FILES} files.",
                )

            extract_root = extract_to.resolve()
            bytes_written = 0

            for info in infos:
                target_path = (extract_to / info.filename).resolve()
                if not target_path.is_relative_to(extract_root):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Malicious path traversal detected in archive.",
                    )

                mode = info.external_attr >> 16
                if (mode & 0o170000) == 0o120000:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Symlinks are not allowed in uploaded archives.",
                    )

                if info.is_dir():
                    target_path.mkdir(parents=True, exist_ok=True)
                    continue

                target_path.parent.mkdir(parents=True, exist_ok=True)

                with zf.open(info) as source, open(target_path, "wb") as target:
                    while True:
                        chunk = source.read(_STREAM_CHUNK)
                        if not chunk:
                            break
                        bytes_written += len(chunk)
                        if bytes_written > MAX_EXTRACTED_SIZE:
                            raise HTTPException(
                                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                                detail="Extracted content exceeds the 200MB limit.",
                            )
                        target.write(chunk)

    except zipfile.BadZipFile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted ZIP file.",
        )