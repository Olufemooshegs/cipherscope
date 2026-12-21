"""FastAPI application entry point."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import router as auth_router
from app.api.v1.benchmarks import router as benchmarks_router
from app.api.v1.projects import router as projects_router
from app.api.v1.reports import router as reports_router
from app.api.v1.scans import router as scans_router
from app.core.config import settings
from app.core.database import get_db
from app.core.logging import configure_logging, request_id_var


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)


@app.middleware("http")
async def request_id_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    rid = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    token = request_id_var.set(rid)
    try:
        response = await call_next(request)
    finally:
        request_id_var.reset(token)
    response.headers["X-Request-ID"] = rid
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_frontend_origins_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(
    projects_router, prefix=f"{settings.API_V1_STR}/projects", tags=["projects"]
)
app.include_router(scans_router, prefix=f"{settings.API_V1_STR}", tags=["scans"])
app.include_router(
    benchmarks_router, prefix=f"{settings.API_V1_STR}/benchmarks", tags=["benchmarks"]
)
app.include_router(
    reports_router, prefix=settings.API_V1_STR, tags=["reports"]
)


async def _db_ready(db: AsyncSession) -> bool:
    try:
        await db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False
    return True


@app.get("/health")
async def health_check(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> JSONResponse:
    if await _db_ready(db):
        return JSONResponse(content={"status": "ok"})
    return JSONResponse(
        status_code=503,
        content={"status": "degraded", "detail": "database unreachable"},
    )


@app.get("/health/live")
async def health_live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
async def health_ready(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> JSONResponse:
    if await _db_ready(db):
        return JSONResponse(content={"status": "ok"})
    return JSONResponse(
        status_code=503,
        content={"status": "not_ready", "detail": "database unreachable"},
    )
