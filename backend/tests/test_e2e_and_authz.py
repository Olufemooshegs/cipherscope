"""End-to-end scan lifecycle and cross-user authorization tests (CSP-09)."""

from __future__ import annotations

import io
import shutil
import uuid as _uuid
import zipfile
from collections.abc import AsyncIterator

import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine

from app.api.v1.scans import UPLOAD_DIR
from app.core.config import settings
from app.core.database import Base
from app.core.database import engine as app_engine
from app.core.rate_limit import reset_rate_limiter
from app.workers.scanner_worker import claim_next_scan, process_scan


@pytest_asyncio.fixture(autouse=True)
async def setup_db() -> AsyncIterator[None]:
    """Wipe and recreate the test database before each test."""
    reset_rate_limiter()
    admin_engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with admin_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    await admin_engine.dispose()
    await app_engine.dispose()
    yield
    admin_engine2 = create_async_engine(settings.DATABASE_URL, echo=False)
    async with admin_engine2.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await admin_engine2.dispose()
    await app_engine.dispose()


async def _register_and_login(client: AsyncClient, email: str) -> dict[str, str]:
    """Register a fresh user and return auth headers."""
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "password123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "password123"},
    )
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _zip_with_md5() -> bytes:
    """Build a ZIP with a Python file that uses MD5."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "app/auth.py",
            "import hashlib\nhashlib.md5(b'data')\n",
        )
    return buf.getvalue()


async def test_e2e_upload_scan_assess_retrieve(client: AsyncClient) -> None:
    """CSP-09: full pipeline — upload ZIP → worker processes → results retrievable."""
    headers = await _register_and_login(client, "e2e@example.com")

    # Create project
    proj = await client.post(
        "/api/v1/projects",
        json={"name": "e2e-test", "description": "test"},
        headers=headers,
    )
    assert proj.status_code == 201
    project_id = proj.json()["id"]

    # Upload ZIP
    upload = await client.post(
        f"/api/v1/projects/{project_id}/scans",
        files={"file": ("project.zip", _zip_with_md5(), "application/zip")},
        headers=headers,
    )
    assert upload.status_code == 202
    scan_id_str = upload.json()["id"]
    scan_id = _uuid.UUID(scan_id_str)
    project_dir = UPLOAD_DIR / scan_id_str

    try:
        # Claim and process via worker functions (direct call, no worker loop)
        claimed = await claim_next_scan()
        assert claimed is not None
        assert claimed.id == scan_id
        assert claimed.status.value == "running"

        await process_scan(scan_id, project_dir)

        # Retrieve results via the API
        results_res = await client.get(
            f"/api/v1/scans/{scan_id_str}/results",
            headers=headers,
        )
        assert results_res.status_code == 200
        results = results_res.json()

        # Exactly one finding for the MD5 usage
        assert len(results) == 1
        finding = results[0]["finding"]
        assert finding["rule_id"] == "PY-HASH-001"
        assert finding["algorithm"] == "MD5"
        assert finding["algorithm_family"] == "hash"
        assert finding["operation"] == "hashing"
        assert finding["file_path"] == "app/auth.py"
        assert finding["language"] == "python"

        # Assessment is present and correct
        assessment = results[0]["assessment"]
        assert assessment["classification"] == "classically_broken"
        assert assessment["priority"] == "high"
        assert len(assessment["recommendations"]) >= 1
        assert assessment["recommendations"][0]["recommended_algorithm"] == "SHA-384"
    finally:
        # Worker loop normally cleans up; direct call does not.
        shutil.rmtree(project_dir, ignore_errors=True)
        (UPLOAD_DIR / f"{scan_id_str}.zip").unlink(missing_ok=True)


async def test_cross_user_scan_access_denied(client: AsyncClient) -> None:
    """CSP-09: User B cannot see User A's scans or results."""
    headers_a = await _register_and_login(client, "usera@example.com")
    headers_b = await _register_and_login(client, "userb@example.com")

    # User A creates project + uploads scan
    proj = await client.post(
        "/api/v1/projects", json={"name": "usera-proj"}, headers=headers_a
    )
    project_id = proj.json()["id"]

    upload = await client.post(
        f"/api/v1/projects/{project_id}/scans",
        files={"file": ("t.zip", _zip_with_md5(), "application/zip")},
        headers=headers_a,
    )
    assert upload.status_code == 202
    scan_id_str = upload.json()["id"]
    project_dir = UPLOAD_DIR / scan_id_str
    try:
        # User B tries to read User A's scan — 404 (not 403) to not leak existence
        r1 = await client.get(f"/api/v1/scans/{scan_id_str}", headers=headers_b)
        assert r1.status_code == 404

        # User B tries to read User A's results — 404
        r2 = await client.get(
            f"/api/v1/scans/{scan_id_str}/results", headers=headers_b
        )
        assert r2.status_code == 404

        # User B tries to list scans for User A's project — empty list, not the scans
        r3 = await client.get(
            f"/api/v1/projects/{project_id}/scans", headers=headers_b
        )
        assert r3.status_code == 200
        assert r3.json() == []

        # User B tries to upload to User A's project — 404
        r4 = await client.post(
            f"/api/v1/projects/{project_id}/scans",
            files={"file": ("t2.zip", _zip_with_md5(), "application/zip")},
            headers=headers_b,
        )
        assert r4.status_code == 404

        # User B tries to read User A's project — 404
        r5 = await client.get(f"/api/v1/projects/{project_id}", headers=headers_b)
        assert r5.status_code == 404
    finally:
        shutil.rmtree(project_dir, ignore_errors=True)
        (UPLOAD_DIR / f"{scan_id_str}.zip").unlink(missing_ok=True)


async def test_failed_upload_cleans_up_temp_files(client: AsyncClient) -> None:
    """CSP-09 (also CSP-03): malformed upload leaves no residual files."""
    headers = await _register_and_login(client, "cleanup@example.com")

    proj = await client.post(
        "/api/v1/projects", json={"name": "cleanup-test"}, headers=headers
    )
    project_id = proj.json()["id"]

    before = (
        {p.name for p in UPLOAD_DIR.iterdir()}
        if UPLOAD_DIR.exists()
        else set()
    )

    # Upload something that is not a valid ZIP
    resp = await client.post(
        f"/api/v1/projects/{project_id}/scans",
        files={"file": ("bad.zip", b"not a zip file at all", "application/zip")},
        headers=headers,
    )
    assert resp.status_code == 400

    after = (
        {p.name for p in UPLOAD_DIR.iterdir()}
        if UPLOAD_DIR.exists()
        else set()
    )
    assert after == before, (
        f"Upload failed but left files behind: {after - before}"
    )