"""Tests for worker lifecycle recovery (CSP-02)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.core.database import AsyncSessionLocal, Base
from app.core.database import engine as app_engine
from app.models.project import Project
from app.models.scan import Scan, ScanStatus
from app.models.user import User
from app.workers.scanner_worker import (
    STALE_HEARTBEAT_SECONDS,
    WORKER_ID,
    claim_next_scan,
    recover_stale_scans,
)


@pytest_asyncio.fixture(autouse=True)
async def fresh_db() -> None:
    admin_engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with admin_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    await admin_engine.dispose()

    # Clear the app's shared connection pool. asyncpg caches prepared
    # statements per connection; a DROP/CREATE of the scanstatus enum
    # gives it a new OID, and any pooled connection still referencing the
    # old OID fails with "cache lookup failed for type <oid>".
    await app_engine.dispose()

    yield

    admin_engine2 = create_async_engine(settings.DATABASE_URL, echo=False)
    async with admin_engine2.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await admin_engine2.dispose()
    await app_engine.dispose()


async def _make_scan(
    *,
    status: ScanStatus,
    heartbeat_at: datetime | None = None,
    attempt_count: int = 0,
    max_attempts: int = 2,
    worker_id: str | None = None,
) -> Scan:
    async with AsyncSessionLocal() as db:
        suffix = uuid.uuid4().hex[:8]
        user = User(
            email=f"u{suffix}@example.com",
            hashed_password="x",
        )
        db.add(user)
        await db.flush()
        project = Project(owner_id=user.id, name="test")
        db.add(project)
        await db.flush()
        scan = Scan(
            project_id=project.id,
            status=status,
            heartbeat_at=heartbeat_at,
            attempt_count=attempt_count,
            max_attempts=max_attempts,
            worker_id=worker_id,
        )
        db.add(scan)
        await db.commit()
        await db.refresh(scan)
        return scan


def _stale_time() -> datetime:
    return datetime.now(UTC) - timedelta(
        seconds=STALE_HEARTBEAT_SECONDS + 30
    )


async def test_recover_stale_scan_resets_to_pending() -> None:
    """Stale running scan below max attempts → back to pending."""
    scan = await _make_scan(
        status=ScanStatus.running,
        heartbeat_at=_stale_time(),
        attempt_count=1,
        max_attempts=2,
        worker_id="worker-A",
    )

    recovered = await recover_stale_scans()
    assert recovered == 1

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Scan).where(Scan.id == scan.id))
        refreshed = result.scalar_one()
        assert refreshed.status == ScanStatus.pending
        assert refreshed.heartbeat_at is None
        assert refreshed.worker_id is None


async def test_recover_stale_scan_marks_failed_at_max_attempts() -> None:
    """Stale running scan at max attempts → failed, not requeued."""
    scan = await _make_scan(
        status=ScanStatus.running,
        heartbeat_at=_stale_time(),
        attempt_count=2,
        max_attempts=2,
        worker_id="worker-A",
    )

    recovered = await recover_stale_scans()
    assert recovered == 1

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Scan).where(Scan.id == scan.id))
        refreshed = result.scalar_one()
        assert refreshed.status == ScanStatus.failed
        assert refreshed.error_message is not None
        assert "stale heartbeat" in refreshed.error_message
        assert refreshed.completed_at is not None


async def test_recover_fresh_heartbeat_is_untouched() -> None:
    """Running scan with fresh heartbeat must not be touched."""
    fresh = datetime.now(UTC) - timedelta(seconds=5)
    scan = await _make_scan(
        status=ScanStatus.running,
        heartbeat_at=fresh,
        attempt_count=1,
        max_attempts=2,
        worker_id="worker-A",
    )

    recovered = await recover_stale_scans()
    assert recovered == 0

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Scan).where(Scan.id == scan.id))
        refreshed = result.scalar_one()
        assert refreshed.status == ScanStatus.running
        assert refreshed.worker_id == "worker-A"


async def test_recover_scan_with_null_heartbeat() -> None:
    """Running scan with heartbeat_at=NULL (pre-migration) is treated as stale."""
    scan = await _make_scan(
        status=ScanStatus.running,
        heartbeat_at=None,
        attempt_count=0,
        max_attempts=2,
    )

    recovered = await recover_stale_scans()
    assert recovered == 1

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Scan).where(Scan.id == scan.id))
        refreshed = result.scalar_one()
        assert refreshed.status == ScanStatus.pending


async def test_claim_increments_attempt_count() -> None:
    scan = await _make_scan(
        status=ScanStatus.pending,
        attempt_count=0,
        max_attempts=2,
    )

    claimed = await claim_next_scan()
    assert claimed is not None
    assert claimed.id == scan.id
    assert claimed.status == ScanStatus.running
    assert claimed.attempt_count == 1
    assert claimed.worker_id == WORKER_ID
    assert claimed.started_at is not None
    assert claimed.heartbeat_at is not None


async def test_claim_returns_none_when_no_pending() -> None:
    # No scans at all
    assert await claim_next_scan() is None

    # A running scan should not be claimed
    await _make_scan(status=ScanStatus.running, heartbeat_at=_stale_time())
    assert await claim_next_scan() is None


async def test_pending_scan_not_touched_by_recovery() -> None:
    """Pending scans must not be affected by recovery sweep."""
    scan = await _make_scan(
        status=ScanStatus.pending,
        heartbeat_at=None,
        attempt_count=0,
        max_attempts=2,
    )

    recovered = await recover_stale_scans()
    assert recovered == 0

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Scan).where(Scan.id == scan.id))
        refreshed = result.scalar_one()
        assert refreshed.status == ScanStatus.pending
        assert refreshed.attempt_count == 0