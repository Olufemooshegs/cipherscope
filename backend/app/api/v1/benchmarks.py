"""Benchmark API routes (M4 app integration / CSP-04)."""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.rate_limit import rate_limit
from app.models.benchmark import BenchmarkRun
from app.models.user import User
from app.schemas.benchmark import AlgorithmInfo, BenchmarkRunCreate, BenchmarkRunOut

router = APIRouter()

# Static catalog. Names must match the worker dispatch in scanner_worker.py.
_ALGORITHMS: list[dict[str, Any]] = [
    {
        "name": "X25519",
        "category": "key_agreement",
        "description": "Classical Diffie-Hellman key agreement (32-byte keys).",
    },
    {
        "name": "RSA-2048",
        "category": "signature",
        "description": "Classical RSA signatures (PKCS#1 v1.5 + SHA-256).",
    },
    {
        "name": "ECDSA-P256",
        "category": "signature",
        "description": "Classical elliptic-curve signatures (NIST P-256 + SHA-256).",
    },
    {
        "name": "ML-KEM-768",
        "category": "kem",
        "description": "Post-quantum key encapsulation (FIPS 203, NIST level 3).",
        "requires": "pq",
    },
    {
        "name": "ML-KEM-1024",
        "category": "kem",
        "description": "Post-quantum key encapsulation (FIPS 203, NIST level 5).",
        "requires": "pq",
    },
    {
        "name": "ML-DSA-44",
        "category": "signature",
        "description": "Post-quantum signature (FIPS 204, NIST level 2).",
        "requires": "pq",
    },
    {
        "name": "ML-DSA-65",
        "category": "signature",
        "description": "Post-quantum signature (FIPS 204, NIST level 3).",
        "requires": "pq",
    },
    {
        "name": "ML-DSA-87",
        "category": "signature",
        "description": "Post-quantum signature (FIPS 204, NIST level 5).",
        "requires": "pq",
    },
]


def _pq_available() -> bool:
    """True if the running cryptography backend exposes ML-KEM / ML-DSA."""
    try:
        from cipherscope_bench.benchmark import pq_available

        return bool(pq_available())
    except Exception:  # noqa: BLE001
        return False


@router.get("/algorithms", response_model=list[AlgorithmInfo])
async def list_algorithms() -> list[AlgorithmInfo]:
    """Return supported benchmark algorithms (excluding PQ if unavailable)."""
    pq = _pq_available()
    return [
        AlgorithmInfo(**a)
        for a in _ALGORITHMS
        if a.get("requires") != "pq" or pq
    ]


@router.post(
    "/runs",
    response_model=BenchmarkRunOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_benchmark_run(
    body: BenchmarkRunCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    _: object = Depends(
        rate_limit("benchmark-run", max_requests=5, window_seconds=60)
    ),
) -> BenchmarkRun:
    """Create a pending benchmark run. Worker picks it up within ~2 seconds."""
    if body.algorithms is not None:
        known = {a["name"] for a in _ALGORITHMS}
        unknown = [a for a in body.algorithms if a not in known]
        if unknown:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown algorithm(s): {', '.join(unknown)}",
            )

    run = BenchmarkRun(
        owner_id=current_user.id,
        iterations=body.iterations,
        algorithms=body.algorithms,
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)
    return run


@router.get("/runs", response_model=list[BenchmarkRunOut])
async def list_benchmark_runs(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[BenchmarkRun]:
    result = await db.execute(
        select(BenchmarkRun)
        .where(BenchmarkRun.owner_id == current_user.id)
        .order_by(BenchmarkRun.created_at.desc())
        .limit(50)
    )
    return list(result.scalars().all())


@router.get("/runs/{run_id}", response_model=BenchmarkRunOut)
async def get_benchmark_run(
    run_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> BenchmarkRun:
    result = await db.execute(
        select(BenchmarkRun).where(
            BenchmarkRun.id == run_id,
            BenchmarkRun.owner_id == current_user.id,
        )
    )
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Benchmark run not found")
    return run


@router.get("/runs/{run_id}/results")
async def get_benchmark_results(
    run_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict[str, Any]:
    result = await db.execute(
        select(BenchmarkRun).where(
            BenchmarkRun.id == run_id,
            BenchmarkRun.owner_id == current_user.id,
        )
    )
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Benchmark run not found")
    return {
        "id": str(run.id),
        "status": run.status.value,
        "environment": run.environment,
        "results": run.results or [],
    }