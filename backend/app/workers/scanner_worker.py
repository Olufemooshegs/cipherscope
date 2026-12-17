"""Background worker that processes pending scans."""

from __future__ import annotations

import asyncio
import logging
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.logging import configure_logging
from app.models.assessment import Assessment
from app.models.finding import Finding
from app.models.scan import Scan, ScanStatus
from cipherscope_assessment import Assessor
from cipherscope_scanner import Scanner

configure_logging()
logger = logging.getLogger("worker")

UPLOAD_DIR = Path("/tmp/cipherscope_uploads")


async def process_scan(scan_id: uuid.UUID, project_dir: Path) -> None:
    logger.info(f"Starting scan {scan_id}...")

    # 1. Run M1 Scanner
    scanner = Scanner(scan_id=str(scan_id))
    scan_result = scanner.scan_path(project_dir)
    logger.info(f"Scanner found {scan_result.summary.total_findings} findings.")

    # 2. Run M2 Assessor
    assessor = Assessor()
    assessments = assessor.assess_many(scan_result.findings)

    # 3. Save to Database
    async with AsyncSessionLocal() as db:
        for finding, assessment in zip(scan_result.findings, assessments):
            db_finding = Finding(
                scan_id=scan_id,
                rule_id=finding.rule_id,
                algorithm=finding.algorithm,
                algorithm_family=finding.algorithm_family.value,
                operation=finding.operation.value,
                file_path=finding.file_path,
                line_number=finding.line_number,
                language=finding.language,
                confidence=finding.confidence.value,
                evidence=finding.evidence,
            )
            db.add(db_finding)
            await db.flush()  # Generate the finding ID

            db_assessment = Assessment(
                finding_id=db_finding.id,
                classification=assessment.classification.value,
                priority=assessment.priority.value,
                confidence=assessment.confidence.value,
                explanation=assessment.explanation,
                limitations=[l.value for l in assessment.limitations],
                recommendations=[
                    r.model_dump(mode="json") for r in assessment.recommendations
                ],
            )
            db.add(db_assessment)

        # Update scan status
        result = await db.execute(select(Scan).where(Scan.id == scan_id))
        scan = result.scalar_one()
        scan.status = ScanStatus.completed
        scan.scanner_version = scan_result.scanner_version
        scan.assessor_version = assessor.assessor_version
        scan.completed_at = datetime.now(UTC)

        await db.commit()
    logger.info(f"Scan {scan_id} completed and saved.")


async def worker_loop() -> None:
    logger.info("Worker started. Polling for pending scans...")
    while True:
        try:
            async with AsyncSessionLocal() as db:
                # Claim a pending scan safely using SKIP LOCKED
                result = await db.execute(
                    select(Scan)
                    .where(Scan.status == ScanStatus.pending)
                    .with_for_update(skip_locked=True)
                    .limit(1)
                )
                scan = result.scalar_one_or_none()

                if scan:
                    scan.status = ScanStatus.running
                    await db.commit()
                    await db.refresh(scan)
                    logger.info(f"Claimed scan {scan.id}")

            if scan:
                project_dir = UPLOAD_DIR / str(scan.id)
                if not project_dir.exists():
                    raise FileNotFoundError(f"Missing extracted directory: {project_dir}")

                try:
                    await process_scan(scan.id, project_dir)
                except Exception as exc:
                    logger.exception(f"Scan {scan.id} failed.")
                    async with AsyncSessionLocal() as fail_db:
                        fail_result = await fail_db.execute(
                            select(Scan).where(Scan.id == scan.id)
                        )
                        fail_scan = fail_result.scalar_one()
                        fail_scan.status = ScanStatus.failed
                        fail_scan.error_message = str(exc)
                        fail_scan.completed_at = datetime.now(UTC)
                        await fail_db.commit()
                finally:
                    # Clean up disk
                    shutil.rmtree(project_dir, ignore_errors=True)
                    zip_path = UPLOAD_DIR / f"{scan.id}.zip"
                    zip_path.unlink(missing_ok=True)
            else:
                # Sleep if no pending scans found
                await asyncio.sleep(2)

        except Exception as e:  # noqa: BLE001
            logger.error(f"Worker loop error: {e}")
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(worker_loop())
