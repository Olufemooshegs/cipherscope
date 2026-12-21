"""Report generation and retrieval endpoints (M5 integration / CSP-04)."""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.finding import Finding
from app.models.project import Project
from app.models.report import Report
from app.models.scan import Scan, ScanStatus
from app.models.user import User
from app.schemas.report import ReportCreate, ReportOut, ReportSummary
from app.services.report_generator import build_scan_report, render_report_pdf

router = APIRouter()


async def _owned_project(
    db: AsyncSession, project_id: uuid.UUID, user_id: uuid.UUID
) -> Project:
    result = await db.execute(
        select(Project).where(
            Project.id == project_id, Project.owner_id == user_id
        )
    )
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


async def _owned_report(
    db: AsyncSession, report_id: uuid.UUID, user_id: uuid.UUID
) -> Report:
    result = await db.execute(
        select(Report)
        .join(Project, Project.id == Report.project_id)
        .where(Report.id == report_id, Project.owner_id == user_id)
    )
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.post(
    "/projects/{project_id}/reports",
    response_model=ReportSummary,
    status_code=status.HTTP_201_CREATED,
)
async def create_report(
    project_id: uuid.UUID,
    body: ReportCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Report:
    """Generate a report from a completed scan.

    If ``scan_id`` is omitted, the latest completed scan for the project is
    used. If the project has no completed scan, returns 400.
    """
    project = await _owned_project(db, project_id, current_user.id)

    if body.scan_id is not None:
        scan_result = await db.execute(
            select(Scan).where(
                Scan.id == body.scan_id,
                Scan.project_id == project_id,
                Scan.status == ScanStatus.completed,
            )
        )
        scan = scan_result.scalar_one_or_none()
        if scan is None:
            raise HTTPException(
                status_code=404,
                detail="Scan not found in this project or not completed.",
            )
    else:
        latest = await db.execute(
            select(Scan)
            .where(
                Scan.project_id == project_id,
                Scan.status == ScanStatus.completed,
            )
            .order_by(Scan.completed_at.desc().nullslast())
            .limit(1)
        )
        scan = latest.scalar_one_or_none()
        if scan is None:
            raise HTTPException(
                status_code=400,
                detail="Project has no completed scans to report on.",
            )

    findings_result = await db.execute(
        select(Finding)
        .where(Finding.scan_id == scan.id)
        .options(selectinload(Finding.assessment))
        .order_by(Finding.file_path, Finding.line_number, Finding.rule_id)
    )
    findings = findings_result.scalars().all()

    results_for_payload: list[dict[str, Any]] = []
    for f in findings:
        if f.assessment is None:
            continue
        results_for_payload.append(
            {
                "finding": {
                    "rule_id": f.rule_id,
                    "algorithm": f.algorithm,
                    "algorithm_family": f.algorithm_family,
                    "operation": f.operation,
                    "file_path": f.file_path,
                    "line_number": f.line_number,
                    "language": f.language,
                    "confidence": f.confidence,
                    "evidence": f.evidence,
                },
                "assessment": {
                    "classification": f.assessment.classification,
                    "priority": f.assessment.priority,
                    "confidence": f.assessment.confidence,
                    "explanation": f.assessment.explanation,
                    "limitations": f.assessment.limitations,
                    "recommendations": f.assessment.recommendations,
                },
            }
        )

    payload = build_scan_report(
        project={
            "id": str(project.id),
            "name": project.name,
            "description": project.description,
        },
        scan={
            "id": str(scan.id),
            "status": scan.status.value,
            "scanner_version": scan.scanner_version,
            "assessor_version": scan.assessor_version,
            "created_at": scan.created_at.isoformat() if scan.created_at else None,
            "completed_at": scan.completed_at.isoformat() if scan.completed_at else None,
            "summary": {"total_findings": len(results_for_payload)},
        },
        results=results_for_payload,
        generated_by_email=current_user.email,
        scanner_version=scan.scanner_version,
        assessor_version=scan.assessor_version,
    )

    report = Report(
        project_id=project.id,
        scan_id=scan.id,
        payload=payload,
        created_by=current_user.id,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return report


@router.get(
    "/projects/{project_id}/reports", response_model=list[ReportSummary]
)
async def list_reports(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[Report]:
    await _owned_project(db, project_id, current_user.id)
    result = await db.execute(
        select(Report)
        .where(Report.project_id == project_id)
        .order_by(Report.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/reports/{report_id}", response_model=ReportOut)
async def get_report(
    report_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Report:
    return await _owned_report(db, report_id, current_user.id)


@router.get("/reports/{report_id}/pdf")
async def get_report_pdf(
    report_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Response:
    report = await _owned_report(db, report_id, current_user.id)
    pdf_bytes = render_report_pdf(report.payload)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="report-{report.id}.pdf"'
        },
    )