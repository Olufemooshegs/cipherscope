"""Pydantic schemas for benchmark runs."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class BenchmarkRunCreate(BaseModel):
    iterations: int = Field(default=3, ge=1, le=20)
    algorithms: list[str] | None = Field(
        default=None,
        description="Algorithm names to run. None or empty = all available.",
    )


class BenchmarkRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: str
    iterations: int
    algorithms: list[Any] | None
    environment: dict[str, Any] | None
    results: list[Any] | None
    error_message: str | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None


class AlgorithmInfo(BaseModel):
    name: str
    category: str
    description: str
    requires: str | None = None