"""Scan upload and retrieval routes."""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.rate_limit import rate_limit
from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan, ScanStatus
from app.models.user import User
from app.schemas.scan import ScanOut, ScanResultOut
from app.services.archive import MAX_UPLOAD_SIZE, safe_extract

router = APIRouter()

# CSP-08: cap active scans per user to prevent queue flooding.
MAX_CONCURRENT_SCANS_PER_USER = 5

# We will store uploads in a temporary directory for now
# The worker will read from this path, process it, and delete it.
UPLOAD_DIR = Path("/tmp/cipherscope_uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/projects/{project_id}/scans", response_model=ScanOut, status_code=status.HTTP_202_ACCEPTED)
async def upload_and_scan(
    project_id: uuid.UUID,
    file: Annotated[UploadFile, File(description="Project source code ZIP")],
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    _: object = Depends(rate_limit("scan-upload", max_requests=10, window_seconds=60)),
) -> Scan:
    # 1. Verify project ownership
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    # 1b. CSP-08: per-user concurrent scan quota
    active_count = await db.scalar(
        select(func.count(Scan.id))
        .join(Project)
        .where(Project.owner_id == current_user.id)
        .where(Scan.status.in_([ScanStatus.pending, ScanStatus.running]))
    )
    if (active_count or 0) >= MAX_CONCURRENT_SCANS_PER_USER:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Concurrent scan limit reached ({active_count} active). "
                "Wait for a scan to complete before uploading another."
            ),
        )

    # 1b. CSP-08: per-user concurrent scan quota
    active_count = await db.scalar(
        select(func.count(Scan.id))
        .join(Project)
        .where(Project.owner_id == current_user.id)
        .where(Scan.status.in_([ScanStatus.pending, ScanStatus.running]))
    )
    if (active_count or 0) >= MAX_CONCURRENT_SCANS_PER_USER:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Concurrent scan limit reached ({active_count} active). "
                "Wait for a scan to complete before uploading another."
            ),
        )

    # 2. Validate file type
    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip files are supported")

    # 3. Save the uploaded file temporarily
    scan_id = uuid.uuid4()
    saved_zip_path = UPLOAD_DIR / f"{scan_id}.zip"
    
    # Check size while saving
    size = 0
    with open(saved_zip_path, "wb") as buffer:  # noqa: ASYNC230
        while chunk := await file.read(1024 * 1024): # 1MB chunks
            size += len(chunk)
            if size > MAX_UPLOAD_SIZE:
                buffer.close()
                saved_zip_path.unlink()
                raise HTTPException(status_code=413, detail="File exceeds 50MB limit")
            buffer.write(chunk)

    # 4. Validate the ZIP contents immediately to fail fast
    extract_to = UPLOAD_DIR / str(scan_id)
    extract_to.mkdir(parents=True, exist_ok=True)
    
    try:
        safe_extract(saved_zip_path, extract_to)
    except HTTPException:
        shutil.rmtree(extract_to, ignore_errors=True)
        saved_zip_path.unlink(missing_ok=True)
        raise

    # 5. Create the Scan record (Pending)
    scan = Scan(
        id=scan_id,
        project_id=project_id,
        status=ScanStatus.pending,
    )
    db.add(scan)
    await db.commit()
    await db.refresh(scan)
    
    # Note: The worker process will pick this up based on the 'pending' status
    return scan


@router.get("/projects/{project_id}/scans", response_model=list[ScanOut])
async def list_scans(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[Scan]:
    result = await db.execute(
        select(Scan)
        .join(Project)
        .where(Project.id == project_id, Project.owner_id == current_user.id)
        .order_by(Scan.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/scans/{scan_id}", response_model=ScanOut)
async def get_scan_status(
    scan_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Scan:
    result = await db.execute(
        select(Scan)
        .join(Project)
        .where(Scan.id == scan_id, Project.owner_id == current_user.id)
    )
    scan = result.scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return scan


@router.get("/scans/{scan_id}/results", response_model=list[ScanResultOut])
async def get_scan_results(
    scan_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[dict[str, Any]]:
    # Verify ownership
    scan_result = await db.execute(
        select(Scan)
        .join(Project)
        .where(Scan.id == scan_id, Project.owner_id == current_user.id)
    )
    if not scan_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Scan not found")

    # Fetch findings and their assessments
    result = await db.execute(
        select(Finding)
        .where(Finding.scan_id == scan_id)
        .options(selectinload(Finding.assessment))
    )
    findings = result.scalars().all()
    
    return [
        {"finding": f, "assessment": f.assessment} 
        for f in findings if f.assessment
    ]
