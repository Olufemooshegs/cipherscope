"""API Integration Tests."""

from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.core.database import Base
from app.main import app


@pytest_asyncio.fixture(autouse=True)
async def setup_db() -> None:
    """Wipe and recreate the test database before each test."""
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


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
