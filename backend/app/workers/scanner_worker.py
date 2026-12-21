"""Background worker that processes pending scans.

Worker lifecycle (CSP-02):
- Each worker has a unique WORKER_ID (hostname + pid + random suffix).
- On claim, sets status=running, started_at, heartbeat_at, worker_id, and
  increments attempt_count.
- While processing, a background task renews heartbeat_at every
  HEARTBEAT_INTERVAL_SECONDS.
- On every loop iteration, recover_stale_scans() sweeps scans that are still
  running with a heartbeat older than STALE_HEARTBEAT_SECONDS:
    - If attempt_count >= max_attempts: marks failed.
    - Else: resets to pending so the next claim picks them up.
- Before persisting findings, process_scan verifies worker_id still matches
  its own. If not, results are discarded (another worker took over).
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import socket
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import select, update

from app.core.database import AsyncSessionLocal
from app.core.logging import configure_logging
from app.models.assessment import Assessment
from app.models.benchmark import BenchmarkRun, BenchmarkStatus
from app.models.finding import Finding
from app.models.scan import Scan, ScanStatus
from cipherscope_assessment import Assessor
from cipherscope_scanner import Scanner

configure_logging()
logger = logging.getLogger("worker")

UPLOAD_DIR = Path("/tmp/cipherscope_uploads")

HEARTBEAT_INTERVAL_SECONDS = 15
STALE_HEARTBEAT_SECONDS = 60

WORKER_ID = f"{socket.gethostname()}-{os.getpid()}-{uuid.uuid4().hex[:8]}"


async def _heartbeat_task(scan_id: uuid.UUID, stop: asyncio.Event) -> None:
    """Renew heartbeat_at every HEARTBEAT_INTERVAL_SECONDS until stop is set."""
    while not stop.is_set():
        try:
            await asyncio.wait_for(stop.wait(), timeout=HEARTBEAT_INTERVAL_SECONDS)
            return
        except TimeoutError:
            pass
        try:
            async with AsyncSessionLocal() as db:
                await db.execute(
                    update(Scan)
                    .where(Scan.id == scan_id)
                    .values(heartbeat_at=datetime.now(UTC))
                )
                await db.commit()
        except Exception:
            logger.exception(f"Heartbeat update failed for scan {scan_id}")


async def recover_stale_scans() -> int:
    """Sweep scans stuck in 'running' with stale heartbeat.

    - attempt_count >= max_attempts: mark failed
    - else: reset to pending (attempt_count was already incremented at claim)

    Returns number of scans processed.
    """
    cutoff = datetime.now(UTC) - timedelta(seconds=STALE_HEARTBEAT_SECONDS)
    now = datetime.now(UTC)
    recovered = 0

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Scan)
            .where(Scan.status == ScanStatus.running)
            .where((Scan.heartbeat_at.is_(None)) | (Scan.heartbeat_at < cutoff))
            .with_for_update(skip_locked=True)
        )
        stale_scans = list(result.scalars().all())
        for scan in stale_scans:
            if scan.attempt_count >= scan.max_attempts:
                scan.status = ScanStatus.failed
                scan.error_message = (
                    f"Failed after {scan.attempt_count} attempts (stale heartbeat)"
                )
                scan.completed_at = now
                scan.heartbeat_at = None
                logger.warning(
                    f"Scan {scan.id} marked failed after "
                    f"{scan.attempt_count} attempts"
                )
            else:
                scan.status = ScanStatus.pending
                scan.heartbeat_at = None
                scan.worker_id = None
                logger.info(
                    f"Recovered stale scan {scan.id} "
                    f"(attempt {scan.attempt_count}/{scan.max_attempts})"
                )
            recovered += 1
        await db.commit()
    return recovered


async def claim_next_scan() -> Scan | None:
    """Atomically claim one pending scan, or return None if none available."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Scan)
            .where(Scan.status == ScanStatus.pending)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        scan = result.scalar_one_or_none()
        if scan is None:
            return None

        scan.status = ScanStatus.running
        scan.started_at = datetime.now(UTC)
        scan.heartbeat_at = datetime.now(UTC)
        scan.worker_id = WORKER_ID
        scan.attempt_count += 1
        await db.commit()
        await db.refresh(scan)
        logger.info(
            f"Claimed scan {scan.id} "
            f"(attempt {scan.attempt_count}/{scan.max_attempts})"
        )
        return scan


async def process_scan(scan_id: uuid.UUID, project_dir: Path) -> None:
    logger.info(f"Starting scan {scan_id}...")

    scanner = Scanner(scan_id=str(scan_id))
    scan_result = scanner.scan_path(project_dir)
    logger.info(f"Scanner found {scan_result.summary.total_findings} findings.")

    assessor = Assessor()
    assessments = assessor.assess_many(scan_result.findings)

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Scan).where(Scan.id == scan_id))
        scan = result.scalar_one()
        if scan.worker_id != WORKER_ID:
            logger.warning(
                f"Scan {scan_id} no longer owned by us "
                f"(owner={scan.worker_id}); discarding results"
            )
            return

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
            await db.flush()

            db_assessment = Assessment(
                finding_id=db_finding.id,
                classification=assessment.classification.value,
                priority=assessment.priority.value,
                confidence=assessment.confidence.value,
                explanation=assessment.explanation,
                limitations=[lim.value for lim in assessment.limitations],
                recommendations=[
                    rec.model_dump(mode="json")
                    for rec in assessment.recommendations
                ],
            )
            db.add(db_assessment)

        scan.status = ScanStatus.completed
        scan.scanner_version = scan_result.scanner_version
        scan.assessor_version = assessor.assessor_version
        scan.completed_at = datetime.now(UTC)
        scan.heartbeat_at = None

        await db.commit()
    logger.info(f"Scan {scan_id} completed and saved.")


async def _mark_failed(scan_id: uuid.UUID, error: str) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Scan).where(Scan.id == scan_id))
        scan = result.scalar_one()
        scan.status = ScanStatus.failed
        scan.error_message = error
        scan.completed_at = datetime.now(UTC)
        scan.heartbeat_at = None
        await db.commit()


async def worker_loop() -> None:
    logger.info(
        f"Worker {WORKER_ID} started. Polling for scans and benchmark runs..."
    )
    while True:
        try:
            recovered = await recover_stale_scans()
            if recovered:
                logger.info(f"Recovered {recovered} stale scan(s)")
            recovered_bench = await recover_stale_benchmark_runs()
            if recovered_bench:
                logger.info(f"Recovered {recovered_bench} stale benchmark run(s)")

            scan = await claim_next_scan()

            if scan:
                project_dir = UPLOAD_DIR / str(scan.id)
                stop = asyncio.Event()
                heartbeat = asyncio.create_task(_heartbeat_task(scan.id, stop))
                try:
                    if not project_dir.exists():
                        raise FileNotFoundError(
                            f"Missing extracted directory: {project_dir}"
                        )
                    await process_scan(scan.id, project_dir)
                except Exception as exc:
                    logger.exception(f"Scan {scan.id} failed.")
                    await _mark_failed(scan.id, str(exc))
                finally:
                    stop.set()
                    heartbeat.cancel()
                    try:
                        await heartbeat
                    except asyncio.CancelledError:
                        pass
                    shutil.rmtree(project_dir, ignore_errors=True)
                    zip_path = UPLOAD_DIR / f"{scan.id}.zip"
                    zip_path.unlink(missing_ok=True)
                continue

            bench_run = await claim_next_benchmark_run()
            if bench_run:
                try:
                    await process_benchmark_run(bench_run.id)
                except Exception as exc:
                    logger.exception(f"Benchmark run {bench_run.id} failed.")
                    async with AsyncSessionLocal() as db:
                        result = await db.execute(
                            select(BenchmarkRun).where(BenchmarkRun.id == bench_run.id)
                        )
                        failed = result.scalar_one()
                        failed.status = BenchmarkStatus.failed
                        failed.error_message = str(exc)
                        failed.completed_at = datetime.now(UTC)
                        failed.heartbeat_at = None
                        await db.commit()
                continue

            await asyncio.sleep(2)

        except Exception as e:  # noqa: BLE001
            logger.error(f"Worker loop error: {e}")
            await asyncio.sleep(5)
            
async def recover_stale_benchmark_runs() -> int:
    """Sweep benchmark runs stuck in 'running' with stale heartbeat."""
    cutoff = datetime.now(UTC) - timedelta(seconds=STALE_HEARTBEAT_SECONDS)
    now = datetime.now(UTC)
    recovered = 0

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(BenchmarkRun)
            .where(BenchmarkRun.status == BenchmarkStatus.running)
            .where(
                (BenchmarkRun.heartbeat_at.is_(None))
                | (BenchmarkRun.heartbeat_at < cutoff)
            )
            .with_for_update(skip_locked=True)
        )
        stale = list(result.scalars().all())
        for run in stale:
            if run.attempt_count >= run.max_attempts:
                run.status = BenchmarkStatus.failed
                run.error_message = (
                    f"Failed after {run.attempt_count} attempts (stale heartbeat)"
                )
                run.completed_at = now
                run.heartbeat_at = None
            else:
                run.status = BenchmarkStatus.pending
                run.heartbeat_at = None
                run.worker_id = None
            recovered += 1
        await db.commit()
    return recovered


async def claim_next_benchmark_run() -> BenchmarkRun | None:
    """Atomically claim one pending benchmark run, or None."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(BenchmarkRun)
            .where(BenchmarkRun.status == BenchmarkStatus.pending)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        run = result.scalar_one_or_none()
        if run is None:
            return None

        run.status = BenchmarkStatus.running
        run.started_at = datetime.now(UTC)
        run.heartbeat_at = datetime.now(UTC)
        run.worker_id = WORKER_ID
        run.attempt_count += 1
        await db.commit()
        await db.refresh(run)
        return run


async def process_benchmark_run(run_id: uuid.UUID) -> None:
    """Run the benchmark algorithms for a claimed run and persist results."""
    from dataclasses import asdict

    from cipherscope_bench.benchmark import (
        benchmark_ecdsa,
        benchmark_mldsa,
        benchmark_mlkem,
        benchmark_rsa,
        benchmark_x25519,
        environment_metadata,
        pq_available,
    )

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(BenchmarkRun).where(BenchmarkRun.id == run_id))
        run = result.scalar_one()
        if run.worker_id != WORKER_ID:
            logger.warning(f"Benchmark run {run_id} no longer owned by us")
            return
        iterations = run.iterations
        requested = list(run.algorithms) if run.algorithms else None

    all_names = [
        "X25519", "RSA-2048", "ECDSA-P256",
        "ML-KEM-768", "ML-KEM-1024",
        "ML-DSA-44", "ML-DSA-65", "ML-DSA-87",
    ]
    targets = requested or all_names

    results_list: list[dict[str, object]] = []
    pq = pq_available()

    for name in targets:
        if name == "X25519":
            results_list.append(asdict(benchmark_x25519(iterations)))
        elif name == "RSA-2048":
            results_list.append(asdict(benchmark_rsa(iterations)))
        elif name == "ECDSA-P256":
            results_list.append(asdict(benchmark_ecdsa(iterations)))
        elif name.startswith("ML-") and pq:
            from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem

            if name == "ML-KEM-768":
                results_list.append(
                    asdict(benchmark_mlkem("ML-KEM-768", mlkem.MLKEM768PrivateKey, iterations))
                )
            elif name == "ML-KEM-1024":
                results_list.append(
                    asdict(benchmark_mlkem("ML-KEM-1024", mlkem.MLKEM1024PrivateKey, iterations))
                )
            elif name == "ML-DSA-44":
                results_list.append(
                    asdict(benchmark_mldsa("ML-DSA-44", mldsa.MLDSA44PrivateKey, iterations))
                )
            elif name == "ML-DSA-65":
                results_list.append(
                    asdict(benchmark_mldsa("ML-DSA-65", mldsa.MLDSA65PrivateKey, iterations))
                )
            elif name == "ML-DSA-87":
                results_list.append(
                    asdict(benchmark_mldsa("ML-DSA-87", mldsa.MLDSA87PrivateKey, iterations))
                )

    env = environment_metadata()

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(BenchmarkRun).where(BenchmarkRun.id == run_id))
        run = result.scalar_one()
        if run.worker_id != WORKER_ID:
            return
        run.status = BenchmarkStatus.completed
        run.environment = env
        run.results = results_list
        run.completed_at = datetime.now(UTC)
        run.heartbeat_at = None
        await db.commit()
    logger.info(f"Benchmark run {run_id} completed ({len(results_list)} results).")
if __name__ == "__main__":
    asyncio.run(worker_loop())