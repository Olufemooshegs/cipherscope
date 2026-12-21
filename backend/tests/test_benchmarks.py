"""Tests for the benchmark API and worker integration (CSP-04)."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.core.database import Base
from app.core.database import engine as app_engine
from app.core.rate_limit import reset_rate_limiter
from app.models.benchmark import BenchmarkStatus
from app.workers.scanner_worker import (
    claim_next_benchmark_run,
    process_benchmark_run,
)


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


async def test_list_algorithms(client: AsyncClient) -> None:
    headers = await _register_and_login(client, "algos@example.com")
    resp = await client.get("/api/v1/benchmarks/algorithms", headers=headers)
    assert resp.status_code == 200
    names = {a["name"] for a in resp.json()}
    # Classical always present
    assert "X25519" in names
    assert "RSA-2048" in names
    assert "ECDSA-P256" in names


async def test_create_run_rejects_unknown_algorithm(client: AsyncClient) -> None:
    headers = await _register_and_login(client, "badalgo@example.com")
    resp = await client.post(
        "/api/v1/benchmarks/runs",
        json={"iterations": 1, "algorithms": ["NON-EXISTENT-99"]},
        headers=headers,
    )
    assert resp.status_code == 400
    assert "Unknown algorithm" in resp.json()["detail"]


async def test_create_run_returns_pending(client: AsyncClient) -> None:
    headers = await _register_and_login(client, "create@example.com")
    resp = await client.post(
        "/api/v1/benchmarks/runs",
        json={"iterations": 1, "algorithms": ["X25519"]},
        headers=headers,
    )
    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "pending"
    assert body["iterations"] == 1
    assert body["algorithms"] == ["X25519"]
    assert body["results"] is None


async def test_worker_processes_benchmark_run(client: AsyncClient) -> None:
    """End-to-end: create → worker claims → completes → results retrievable."""
    headers = await _register_and_login(client, "worker@example.com")

    # Create a small run (X25519 with 1 iteration — fast)
    create = await client.post(
        "/api/v1/benchmarks/runs",
        json={"iterations": 1, "algorithms": ["X25519"]},
        headers=headers,
    )
    assert create.status_code == 202
    run_id = create.json()["id"]

    # Worker claims it
    claimed = await claim_next_benchmark_run()
    assert claimed is not None
    assert str(claimed.id) == run_id
    assert claimed.status == BenchmarkStatus.running

    # Process
    import uuid as _uuid

    await process_benchmark_run(_uuid.UUID(run_id))

    # Retrieve via API
    resp = await client.get(
        f"/api/v1/benchmarks/runs/{run_id}/results", headers=headers
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "completed"
    assert data["environment"]["cryptography_version"]
    assert len(data["results"]) == 1
    result = data["results"][0]
    assert result["algorithm"] == "X25519"
    assert result["category"] == "key_agreement"
    assert result["public_key_bytes"] == 32


async def test_cross_user_access_denied(client: AsyncClient) -> None:
    """User B cannot read User A's benchmark runs."""
    headers_a = await _register_and_login(client, "usera@example.com")
    headers_b = await _register_and_login(client, "userb@example.com")

    create = await client.post(
        "/api/v1/benchmarks/runs",
        json={"iterations": 1, "algorithms": ["X25519"]},
        headers=headers_a,
    )
    run_id = create.json()["id"]

    # User B cannot get run
    resp = await client.get(f"/api/v1/benchmarks/runs/{run_id}", headers=headers_b)
    assert resp.status_code == 404

    # User B cannot get results
    resp = await client.get(
        f"/api/v1/benchmarks/runs/{run_id}/results", headers=headers_b
    )
    assert resp.status_code == 404

    # User B's list is empty
    resp = await client.get("/api/v1/benchmarks/runs", headers=headers_b)
    assert resp.status_code == 200
    assert resp.json() == []


async def test_list_runs_returns_own_only(client: AsyncClient) -> None:
    headers_a = await _register_and_login(client, "lista@example.com")
    headers_b = await _register_and_login(client, "listb@example.com")

    await client.post(
        "/api/v1/benchmarks/runs",
        json={"iterations": 1, "algorithms": ["X25519"]},
        headers=headers_a,
    )
    await client.post(
        "/api/v1/benchmarks/runs",
        json={"iterations": 1, "algorithms": ["X25519"]},
        headers=headers_b,
    )

    resp_a = await client.get("/api/v1/benchmarks/runs", headers=headers_a)
    resp_b = await client.get("/api/v1/benchmarks/runs", headers=headers_b)
    assert len(resp_a.json()) == 1
    assert len(resp_b.json()) == 1