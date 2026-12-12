"""Pydantic schemas for Scans and Results."""

from __future__ import annotations
from typing import Any

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.scan import ScanStatus


class ScanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: uuid.UUID
    project_id: uuid.UUID
    status: ScanStatus
    error_message: str | None
    created_at: datetime
    completed_at: datetime | None

class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    rule_id: str
    algorithm: str
    algorithm_family: str
    operation: str
    file_path: str
    line_number: int
    language: str
    confidence: str
    evidence: str

class AssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    classification: str
    priority: str
    confidence: str
    explanation: str
    limitations: list[Any]
    recommendations: list[Any]

class ScanResultOut(BaseModel):
    finding: FindingOut
    assessment: AssessmentOut
