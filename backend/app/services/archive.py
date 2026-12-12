"""Safe ZIP archive extraction service."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from fastapi import HTTPException, status

MAX_UPLOAD_SIZE = 50 * 1024 * 1024  # 50 MB
MAX_EXTRACTED_SIZE = 200 * 1024 * 1024  # 200 MB
MAX_FILES = 5000


def safe_extract(zip_path: Path, extract_to: Path) -> None:
    """Safely extract a ZIP file, mitigating zip bombs and path traversal."""
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            # 1. Check total uncompressed size to prevent zip bombs
            total_size = sum(info.file_size for info in zf.infolist())
            if total_size > MAX_EXTRACTED_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Archive uncompressed size exceeds the 200MB limit.",
                )

            # 2. Check file count
            if len(zf.infolist()) > MAX_FILES:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Archive contains more than {MAX_FILES} files.",
                )

            # 3. Extract safely
            for info in zf.infolist():
                # Prevent directory traversal (e.g., ../../etc/passwd)
                target_path = (extract_to / info.filename).resolve()
                if not target_path.is_relative_to(extract_to.resolve()):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Malicious path traversal detected in archive.",
                    )

                # Prevent symlink extraction (zip symlinks can escape the directory)
                mode = info.external_attr >> 16
                if (mode & 0o170000) == 0o120000:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Symlinks are not allowed in uploaded archives.",
                    )

                # Create parent directories if they don't exist
                target_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Extract file
                with zf.open(info) as source, open(target_path, "wb") as target:
                    shutil.copyfileobj(source, target)

    except zipfile.BadZipFile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted ZIP file.",
        )
