"""API Integration Tests."""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import Settings, settings
from app.core.database import Base
from app.core.database import engine as app_engine
from app.core.rate_limit import reset_rate_limiter
from app.main import app


@pytest_asyncio.fixture(autouse=True)
async def setup_db() -> None:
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


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_health_check(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_register_and_login(client: AsyncClient) -> None:
    # 1. Register
    reg_response = await client.post(
        "/api/v1/auth/register",
        json={"email": "test@example.com", "password": "securepassword"},
    )
    assert reg_response.status_code == 201
    assert reg_response.json()["email"] == "test@example.com"

    # 2. Login
    login_response = await client.post(
        "/api/v1/auth/login",
        data={"username": "test@example.com", "password": "securepassword"},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    assert token

    # 3. Access protected endpoint
    me_response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "test@example.com"


async def test_project_crud(client: AsyncClient) -> None:
    # Register & Login
    await client.post(
        "/api/v1/auth/register",
        json={"email": "crud@example.com", "password": "password123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        data={"username": "crud@example.com", "password": "password123"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create
    create_res = await client.post(
        "/api/v1/projects",
        json={"name": "Test Project", "description": "Hello"},
        headers=headers,
    )
    assert create_res.status_code == 201
    project_id = create_res.json()["id"]

    # Read
    list_res = await client.get("/api/v1/projects", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1
    assert list_res.json()[0]["name"] == "Test Project"

    # Delete
    del_res = await client.delete(f"/api/v1/projects/{project_id}", headers=headers)
    assert del_res.status_code == 204

    # Verify empty
    list_res_2 = await client.get("/api/v1/projects", headers=headers)
    assert len(list_res_2.json()) == 0

async def test_health_live(client: AsyncClient) -> None:
    response = await client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_health_ready(client: AsyncClient) -> None:
    response = await client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_password_too_short_rejected(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "password": "12345"},
    )
    assert response.status_code == 422


async def test_login_rate_limited(client: AsyncClient) -> None:
    for _ in range(5):
        r = await client.post(
            "/api/v1/auth/login",
            data={"username": "nobody@example.com", "password": "wrongpassword"},
        )
        assert r.status_code == 401
    r = await client.post(
        "/api/v1/auth/login",
        data={"username": "nobody@example.com", "password": "wrongpassword"},
    )
    assert r.status_code == 429


def test_production_default_secret_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SECRET_KEY", "dev-secret-key-do-not-use-in-prod")
    with pytest.raises(ValidationError):
        Settings()




async def test_upload_rejected_when_concurrent_limit_reached(
    client: AsyncClient,
) -> None:
    """CSP-08: rejects upload when user already has 5 active scans."""
    import io
    import uuid as _uuid
    import zipfile

    from app.core.database import AsyncSessionLocal
    from app.models.scan import Scan, ScanStatus

    # Register + login
    await client.post(
        "/api/v1/auth/register",
        json={"email": "quota@example.com", "password": "password123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        data={"username": "quota@example.com", "password": "password123"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create project
    proj = await client.post(
        "/api/v1/projects", json={"name": "quota-test"}, headers=headers
    )
    project_id_str = proj.json()["id"]
    project_id = _uuid.UUID(project_id_str)

    # Pre-fill the queue with 5 pending scans
    async with AsyncSessionLocal() as db:
        for _ in range(5):
            db.add(Scan(project_id=project_id, status=ScanStatus.pending))
        await db.commit()

    # Build a minimal valid ZIP
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("test.py", "x = 1\n")
    zip_bytes = buf.getvalue()

    # Attempt upload — expect 429
    response = await client.post(
        f"/api/v1/projects/{project_id_str}/scans",
        files={"file": ("test.zip", zip_bytes, "application/zip")},
        headers=headers,
    )
    assert response.status_code == 429
    assert "limit" in response.json()["detail"].lower()