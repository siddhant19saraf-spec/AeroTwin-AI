"""
AeroTwin AI — Cleanup Periodic Celery Tasks

Scheduled background tasks for system maintenance: data retention
policies, workflow timeouts, temp file cleanup, and audit log
archival. These tasks run on a cron schedule configured in the
scheduler module.

Tasks:
- task_cleanup_old_metrics: Purge metrics data older than retention
- task_cleanup_expired_workflows: Mark timed-out workflows as failed
- task_cleanup_temp_files: Remove temp files older than 24 hours
- task_archive_audit_logs: Archive audit entries beyond retention
"""

import asyncio
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import structlog

from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)


@celery_app.task(queue="default")
def task_cleanup_old_metrics() -> dict:
    """Purge metrics data older than the configured retention period.

    Removes metric entries and aggregated data points that exceed the
    system retention policy to free storage and maintain performance.

    Returns:
        Dict with count of purged metrics and retention info.
    """
    t0 = time.monotonic()
    logger.info("Starting old metrics cleanup")

    try:
        from sqlalchemy import delete

        from app.config import get_settings
        from app.database import async_session_factory
        from app.metrics.models import MetricEntry

        settings = get_settings()
        retention_days = 90
        cutoff = datetime.now(UTC) - timedelta(days=retention_days)

        async def _purge() -> int:
            session = await async_session_factory()
            try:
                stmt = delete(MetricEntry).where(MetricEntry.timestamp < cutoff)
                result = await session.execute(stmt)
                await session.commit()
                return result.rowcount
            finally:
                await session.close()

        purged_count = asyncio.run(_purge())
        elapsed = time.monotonic() - t0

        logger.info(
            "Old metrics cleanup completed",
            purged_count=purged_count,
            retention_days=retention_days,
            elapsed_seconds=round(elapsed, 2),
        )

        return {
            "task": "cleanup_old_metrics",
            "purged_count": purged_count,
            "retention_days": retention_days,
            "cutoff": cutoff.isoformat(),
            "elapsed_seconds": round(elapsed, 2),
        }

    except Exception as exc:
        elapsed = time.monotonic() - t0
        logger.exception("Metrics cleanup failed", elapsed_seconds=round(elapsed, 2))
        return {
            "task": "cleanup_old_metrics",
            "error": str(exc),
            "elapsed_seconds": round(elapsed, 2),
        }


@celery_app.task(queue="default")
def task_cleanup_expired_workflows() -> dict:
    """Mark workflow instances that have timed out as failed.

    Scans for workflows in a running/pending state that have exceeded
    their timeout duration and transitions them to a failed state.

    Returns:
        Dict with count of expired workflows marked as failed.
    """
    t0 = time.monotonic()
    logger.info("Starting expired workflow cleanup")

    try:
        from sqlalchemy import select, update

        from app.config import get_settings
        from app.database import async_session_factory
        from app.models.mission import Mission

        settings = get_settings()
        timeout_minutes = 30
        cutoff = datetime.now(UTC) - timedelta(minutes=timeout_minutes)

        async def _expire() -> int:
            session = await async_session_factory()
            try:
                result = await session.execute(
                    select(Mission.id).where(
                        Mission.status.in_(["pending", "in_progress"]),
                        Mission.created_at < cutoff,
                    )
                )
                expired_ids = [row[0] for row in result.fetchall()]

                if expired_ids:
                    stmt = (
                        update(Mission)
                        .where(Mission.id.in_(expired_ids))
                        .values(
                            status="failed",
                            completed_at=datetime.now(UTC),
                        )
                    )
                    await session.execute(stmt)
                    await session.commit()

                return len(expired_ids)
            finally:
                await session.close()

        expired_count = asyncio.run(_expire())
        elapsed = time.monotonic() - t0

        logger.info(
            "Expired workflow cleanup completed",
            expired_count=expired_count,
            timeout_minutes=timeout_minutes,
            elapsed_seconds=round(elapsed, 2),
        )

        return {
            "task": "cleanup_expired_workflows",
            "expired_count": expired_count,
            "timeout_minutes": timeout_minutes,
            "cutoff": cutoff.isoformat(),
            "elapsed_seconds": round(elapsed, 2),
        }

    except Exception as exc:
        elapsed = time.monotonic() - t0
        logger.exception("Expired workflow cleanup failed", elapsed_seconds=round(elapsed, 2))
        return {
            "task": "cleanup_expired_workflows",
            "error": str(exc),
            "elapsed_seconds": round(elapsed, 2),
        }


@celery_app.task(queue="default")
def task_cleanup_temp_files() -> dict:
    """Remove temporary files older than 24 hours.

    Cleans up the system temp directories to reclaim disk space from
    stale upload chunks, processing artifacts, and cached downloads.

    Returns:
        Dict with count of removed files and freed space.
    """
    t0 = time.monotonic()
    logger.info("Starting temp file cleanup")

    try:
        from app.config import get_settings

        settings = get_settings()
        cutoff = datetime.now(UTC) - timedelta(hours=24)
        temp_dirs = [
            Path("data/temp"),
            Path("data/uploads"),
            Path("data/cache"),
        ]

        removed_count = 0
        freed_bytes = 0

        for temp_dir in temp_dirs:
            if not temp_dir.exists():
                continue

            for file_path in temp_dir.rglob("*"):
                if not file_path.is_file():
                    continue

                mtime = datetime.fromtimestamp(file_path.stat().st_mtime, tz=UTC)
                if mtime < cutoff:
                    file_size = file_path.stat().st_size
                    file_path.unlink(missing_ok=True)
                    removed_count += 1
                    freed_bytes += file_size

            for dir_path in sorted(temp_dir.rglob("*"), key=lambda p: len(str(p)), reverse=True):
                if dir_path.is_dir() and not any(dir_path.iterdir()):
                    dir_path.rmdir()

        elapsed = time.monotonic() - t0
        freed_mb = freed_bytes / (1024 * 1024)

        logger.info(
            "Temp file cleanup completed",
            removed_count=removed_count,
            freed_mb=round(freed_mb, 2),
            elapsed_seconds=round(elapsed, 2),
        )

        return {
            "task": "cleanup_temp_files",
            "removed_count": removed_count,
            "freed_bytes": freed_bytes,
            "freed_mb": round(freed_mb, 2),
            "cutoff": cutoff.isoformat(),
            "elapsed_seconds": round(elapsed, 2),
        }

    except Exception as exc:
        elapsed = time.monotonic() - t0
        logger.exception("Temp file cleanup failed", elapsed_seconds=round(elapsed, 2))
        return {
            "task": "cleanup_temp_files",
            "error": str(exc),
            "elapsed_seconds": round(elapsed, 2),
        }


@celery_app.task(queue="default")
def task_archive_audit_logs() -> dict:
    """Archive audit log entries older than the retention period.

    Moves aged-out audit entries from the active table to a long-term
    archive storage (cloud storage or archive table) to maintain query
    performance on the active audit table.

    Returns:
        Dict with count of archived entries and archive path.
    """
    t0 = time.monotonic()
    logger.info("Starting audit log archival")

    try:
        import json

        from sqlalchemy import select

        from app.audit.models import AuditEntry as AuditEntryModel
        from app.config import get_settings
        from app.database import async_session_factory

        settings = get_settings()
        retention_days = 365
        cutoff = datetime.now(UTC) - timedelta(days=retention_days)

        async def _archive() -> dict:
            session = await async_session_factory()
            try:
                result = await session.execute(
                    select(AuditEntryModel).where(AuditEntryModel.timestamp < cutoff)
                )
                entries = result.scalars().all()

                if not entries:
                    return {"archived_count": 0, "archive_path": None}

                archive_data = [
                    {
                        "id": str(e.id),
                        "action": e.action,
                        "resource_type": e.resource_type,
                        "resource_id": str(e.resource_id) if e.resource_id else None,
                        "actor": e.actor,
                        "timestamp": e.timestamp.isoformat() if e.timestamp else None,
                        "status": e.status,
                        "details": e.details,
                    }
                    for e in entries
                ]

                from datetime import date

                today = date.today()
                archive_blob_name = f"audit_archive/year={today.year}/month={today.month:02d}/audit_{int(t0)}.json"

                try:
                    from google.cloud import storage

                    client = storage.Client()
                    bucket = client.bucket(settings.gcs_artifacts_bucket)
                    blob = bucket.blob(archive_blob_name)
                    blob.upload_from_string(
                        json.dumps(archive_data, default=str),
                        content_type="application/json",
                    )
                    archive_path = f"gs://{settings.gcs_artifacts_bucket}/{archive_blob_name}"
                except Exception:
                    local_archive_dir = Path("data/audit_archive")
                    local_archive_dir.mkdir(parents=True, exist_ok=True)
                    archive_path = str(local_archive_dir / f"audit_{int(t0)}.json")
                    with open(archive_path, "w") as f:
                        json.dump(archive_data, f, default=str)

                entry_ids = [e.id for e in entries]
                from sqlalchemy import delete

                stmt = delete(AuditEntryModel).where(AuditEntryModel.id.in_(entry_ids))
                await session.execute(stmt)
                await session.commit()

                return {
                    "archived_count": len(archive_data),
                    "archive_path": archive_path,
                }
            finally:
                await session.close()

        archive_result = asyncio.run(_archive())
        elapsed = time.monotonic() - t0

        logger.info(
            "Audit log archival completed",
            archived_count=archive_result["archived_count"],
            elapsed_seconds=round(elapsed, 2),
        )

        return {
            "task": "archive_audit_logs",
            "archived_count": archive_result["archived_count"],
            "archive_path": archive_result["archive_path"],
            "retention_days": retention_days,
            "cutoff": cutoff.isoformat(),
            "elapsed_seconds": round(elapsed, 2),
        }

    except Exception as exc:
        elapsed = time.monotonic() - t0
        logger.exception("Audit log archival failed", elapsed_seconds=round(elapsed, 2))
        return {
            "task": "archive_audit_logs",
            "error": str(exc),
            "elapsed_seconds": round(elapsed, 2),
        }
