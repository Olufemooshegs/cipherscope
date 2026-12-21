"""Tests for report generation and retrieval (CSP-04)."""

from __future__ import annotations

import uuid as _uuid
from collections.abc import AsyncIterator

import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.core.database import AsyncSessionLocal, Base
from app.core.database import engine as app_engine
from app.core.rate_limit import reset_rate_limiter
from app.models.assessment import Assessment
from app.models.finding import Finding
from app.models.scan import Scan, ScanStatus


@pytest_asyncio.fixture(autouse=True)
async def setup_db() -> AsyncIterator[None]:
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
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "password123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "password123"},
    )
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


async def _seed_completed_scan(project_id_str: str) -> str:
    async with AsyncSessionLocal() as db:
        scan = Scan(
            project_id=_uuid.UUID(project_id_str),
            status=ScanStatus.completed,
            scanner_version="0.1.0",
            assessor_version="0.1.0",
        )
        db.add(scan)
        await db.flush()

        finding = Finding(
            scan_id=scan.id,
            rule_id="PY-HASH-001",
            algorithm="MD5",
            algorithm_family="hash",
            operation="hashing",
            file_path="app/auth.py",
            line_number=42,
            language="python",
            confidence="high",
            evidence="hashlib.md5(b'x')",
        )
        db.add(finding)
        await db.flush()

        assessment = Assessment(
            finding_id=finding.id,
            classification="classically_broken",
            priority="high",
            confidence="high",
            explanation="MD5 has practical collision attacks today.",
            limitations=[],
            recommendations=[
                {
                    "title": "Replace MD5 with SHA-384",
                    "description": "...",
                    "recommended_algorithm": "SHA-384",
                    "recommended_operation": "hashing",
                    "priority": "high",
                    "references": [],
                    "engineering_considerations": [],
                }
            ],
        )
        db.add(assessment)
        await db.commit()
        return str(scan.id)


async def test_create_report_no_completed_scan(client: AsyncClient) -> None:
    headers = await _register_and_login(client, "noreport@example.com")
    proj = await client.post(
        "/api/v1/projects", json={"name": "empty"}, headers=headers
    )
    project_id = proj.json()["id"]

    resp = await client.post(
        f"/api/v1/projects/{project_id}/reports",
        json={},
        headers=headers,
    )
    assert resp.status_code == 400
    assert "no completed scans" in resp.json()["detail"].lower()


async def test_create_report_and_retrieve_json(client: AsyncClient) -> None:
    headers = await _register_and_login(client, "report@example.com")
    proj = await client.post(
        "/api/v1/projects", json={"name": "report-test"}, headers=headers
    )
    project_id = proj.json()["id"]
    scan_id = await _seed_completed_scan(project_id)

    create = await client.post(
        f"/api/v1/projects/{project_id}/reports",
        json={},
        headers=headers,
    )
    assert create.status_code == 201
    report_id = create.json()["id"]
    assert create.json()["scan_id"] == scan_id

    got = await client.get(f"/api/v1/reports/{report_id}", headers=headers)
    assert got.status_code == 200
    payload = got.json()["payload"]
    assert payload["schema_version"] == "1.0"
    assert payload["project"]["id"] == project_id
    assert payload["scan"]["id"] == scan_id
    assert len(payload["findings"]) == 1
    assert payload["findings"][0]["finding"]["algorithm"] == "MD5"
    assert payload["findings"][0]["assessment"]["classification"] == "classically_broken"
    assert "methodology" in payload
    assert "limitations" in payload["methodology"]


async def test_report_pdf(client: AsyncClient) -> None:
    headers = await _register_and_login(client, "pdf@example.com")
    proj = await client.post(
        "/api/v1/projects", json={"name": "pdf-test"}, headers=headers
    )
    project_id = proj.json()["id"]
    await _seed_completed_scan(project_id)

    create = await client.post(
        f"/api/v1/projects/{project_id}/reports", json={}, headers=headers
    )
    report_id = create.json()["id"]

    pdf = await client.get(f"/api/v1/reports/{report_id}/pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"
    assert "attachment" in pdf.headers["content-disposition"]


async def test_list_reports(client: AsyncClient) -> None:
    headers = await _register_and_login(client, "list@example.com")
    proj = await client.post(
        "/api/v1/projects", json={"name": "list-test"}, headers=headers
    )
    project_id = proj.json()["id"]
    await _seed_completed_scan(project_id)

    for _ in range(2):
        await client.post(
            f"/api/v1/projects/{project_id}/reports", json={}, headers=headers
        )

    lst = await client.get(
        f"/api/v1/projects/{project_id}/reports", headers=headers
    )
    assert lst.status_code == 200
    assert len(lst.json()) == 2
    assert "payload" not in lst.json()[0]


async def test_cross_user_report_access_denied(client: AsyncClient) -> None:
    headers_a = await _register_and_login(client, "usera@example.com")
    headers_b = await _register_and_login(client, "userb@example.com")

    proj = await client.post(
        "/api/v1/projects", json={"name": "authz-test"}, headers=headers_a
    )
    project_id = proj.json()["id"]
    await _seed_completed_scan(project_id)

    create = await client.post(
        f"/api/v1/projects/{project_id}/reports", json={}, headers=headers_a
    )
    report_id = create.json()["id"]

    assert (
        await client.get(f"/api/v1/reports/{report_id}", headers=headers_b)
    ).status_code == 404
    assert (
        await client.get(f"/api/v1/reports/{report_id}/pdf", headers=headers_b)
    ).status_code == 404
    assert (
        await client.get(
            f"/api/v1/projects/{project_id}/reports", headers=headers_b
        )
    ).status_code == 404
    assert (
        await client.post(
            f"/api/v1/projects/{project_id}/reports",
            json={},
            headers=headers_b,
        )
    ).status_code == 404