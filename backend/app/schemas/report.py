"""Pydantic schemas for reports."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ReportCreate(BaseModel):
    scan_id: uuid.UUID | None = None


class ReportSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    scan_id: uuid.UUID
    report_type: str
    created_at: datetime
    created_by: uuid.UUID | None


class ReportOut(ReportSummary):
    payload: dict[str, Any]