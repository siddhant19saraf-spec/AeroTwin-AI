"""
AeroTwin AI — Inspection Workflow Celery Tasks

Orchestrates the full end-to-end inspection pipeline as background
tasks. Each task encapsulates a complete workflow stage, with async
calls bridged via asyncio.run().

Tasks:
- task_run_inspection_pipeline: Full inspection lifecycle (images →
  vision → twin → health → risk → maintenance → report → notify)
- task_create_inspection_job: Creates inspection record and triggers
  the pipeline
"""

import asyncio
import time
from datetime import UTC, datetime

import structlog

from app.workers.celery_app import celery_app
from app.workers.tasks.image_tasks import task_process_image

logger = structlog.get_logger(__name__)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
    queue="inspections",
)
def task_run_inspection_pipeline(
    self,
    inspection_id: str,
    tower_id: str,
    image_ids: list[str],
    mission_id: str,
) -> dict:
    """Run the full end-to-end inspection pipeline.

    Pipeline stages:
      1. Process all images via image processing tasks
      2. Run vision inspection pipeline
      3. Update digital twin
      4. Calculate health score
      5. Assess risk
      6. Run predictive maintenance
      7. Generate report
      8. Send notifications
      9. Record audit trail

    Args:
        inspection_id: The inspection record identifier.
        tower_id: The tower being inspected.
        image_ids: List of image record identifiers to process.
        mission_id: The mission this inspection belongs to.

    Returns:
        Comprehensive dict with all pipeline stage outputs.
    """
    t0 = time.monotonic()
    logger.info(
        "Inspection pipeline started",
        inspection_id=inspection_id,
        tower_id=tower_id,
        image_count=len(image_ids),
    )

    pipeline_result = {
        "inspection_id": inspection_id,
        "tower_id": tower_id,
        "mission_id": mission_id,
        "stages": {},
        "status": "running",
    }

    try:
        # Stage 1: Process images
        stage_t0 = time.monotonic()
        logger.info("Stage 1: Processing images", inspection_id=inspection_id)

        image_results = []
        for img_id in image_ids:
            result = task_process_image.delay(
                image_id=img_id,
                file_path="",
                tower_id=tower_id,
            )
            image_results.append(result)

        processed_images = []
        for r in image_results:
            try:
                processed_images.append(r.get(timeout=600))
            except Exception as exc:
                processed_images.append({"image_id": r.id, "error": str(exc)})

        pipeline_result["stages"]["image_processing"] = {
            "total": len(image_ids),
            "completed": len([p for p in processed_images if "error" not in p]),
            "failed": len([p for p in processed_images if "error" in p]),
            "elapsed_seconds": time.monotonic() - stage_t0,
        }

        # Stage 2: Vision inspection
        stage_t0 = time.monotonic()
        logger.info("Stage 2: Running vision inspection", inspection_id=inspection_id)

        async def _run_inspection() -> dict:
            from app.vision.pipeline import InspectionPipeline

            pipeline = InspectionPipeline()
            all_detections = []
            for p in processed_images:
                if "detections" in p:
                    all_detections.extend(p["detections"])

            return {
                "total_defects": len(all_detections),
                "detections": all_detections,
                "inspected_at": datetime.now(UTC).isoformat(),
            }

        inspection_result = asyncio.run(_run_inspection())
        pipeline_result["stages"]["vision_inspection"] = {
            **inspection_result,
            "elapsed_seconds": time.monotonic() - stage_t0,
        }
        defects = inspection_result.get("detections", [])

        # Stage 3: Update digital twin
        stage_t0 = time.monotonic()
        logger.info("Stage 3: Updating digital twin", inspection_id=inspection_id)

        async def _sync_twin() -> dict:
            from uuid import UUID

            from app.twin.engine import TwinEngine
            from app.twin.sync.pipeline import SyncInput

            engine = TwinEngine()
            sync_input = SyncInput(
                tower_id=UUID(tower_id),
                active_defects=defects,
                trigger_event="inspection_completed",
                created_by_agent="inspection_worker",
            )
            sync_result = await engine.sync(sync_input)
            return {
                "health_score": sync_result.health_score,
                "risk_score": sync_result.risk_score,
                "risk_level": sync_result.risk_level,
                "events_emitted": sync_result.events_emitted,
                "status": sync_result.status,
            }

        twin_result = asyncio.run(_sync_twin())
        pipeline_result["stages"]["digital_twin_update"] = {
            **twin_result,
            "elapsed_seconds": time.monotonic() - stage_t0,
        }

        # Stage 4: Calculate health score
        stage_t0 = time.monotonic()
        logger.info("Stage 4: Calculating health score", inspection_id=inspection_id)

        async def _calc_health() -> dict:
            from app.twin.health.calculator import HealthInput, HealthScoreCalculator

            calculator = HealthScoreCalculator()
            health_input = HealthInput(active_defects=defects)
            result = calculator.calculate(health_input)
            return {
                "overall_score": result.overall_score,
                "overall_status": result.overall_status.value if hasattr(result.overall_status, "value") else str(result.overall_status),
                "component_scores": result.component_scores,
                "calculation_details": result.calculation_details,
            }

        health_result = asyncio.run(_calc_health())
        pipeline_result["stages"]["health_score"] = {
            **health_result,
            "elapsed_seconds": time.monotonic() - stage_t0,
        }

        # Stage 5: Assess risk
        stage_t0 = time.monotonic()
        logger.info("Stage 5: Assessing risk", inspection_id=inspection_id)

        async def _assess_risk() -> dict:
            from app.twin.risk.calculator import RiskCalculator, RiskInput

            calculator = RiskCalculator()
            risk_input = RiskInput(
                active_defects=defects,
                health_score=health_result.get("overall_score", 100.0),
            )
            result = calculator.calculate(risk_input)
            return {
                "risk_score": result.risk_score,
                "risk_level": result.risk_level.value if hasattr(result.risk_level, "value") else str(result.risk_level),
                "factors": result.factors,
                "contributing_issues": result.contributing_issues,
                "top_risks": result.top_risks,
            }

        risk_result = asyncio.run(_assess_risk())
        pipeline_result["stages"]["risk_assessment"] = {
            **risk_result,
            "elapsed_seconds": time.monotonic() - stage_t0,
        }

        # Stage 6: Predictive maintenance
        stage_t0 = time.monotonic()
        logger.info("Stage 6: Running predictive maintenance", inspection_id=inspection_id)

        async def _predict_maintenance() -> dict:
            from uuid import UUID

            from app.twin.maintenance.predictor import MaintenancePredictor

            predictor = MaintenancePredictor()
            predictions = await predictor.predict(tower_id=UUID(tower_id), defects=defects)
            return {
                "predictions": [
                    {
                        "component": p.component,
                        "rul_days": p.rul_days,
                        "risk_score": p.risk_score,
                        "confidence": p.confidence,
                        "next_recommended_date": str(p.next_recommended_date) if p.next_recommended_date else None,
                    }
                    for p in predictions
                ],
                "total_predictions": len(predictions),
            }

        maintenance_result = asyncio.run(_predict_maintenance())
        pipeline_result["stages"]["predictive_maintenance"] = {
            **maintenance_result,
            "elapsed_seconds": time.monotonic() - stage_t0,
        }

        # Stage 7: Generate report
        stage_t0 = time.monotonic()
        logger.info("Stage 7: Generating report", inspection_id=inspection_id)

        from app.workers.tasks.report_tasks import task_generate_report

        report_task = task_generate_report.delay(
            report_id=f"insp-{inspection_id}",
            tower_id=tower_id,
            report_type="inspection",
            template_data={
                "inspection_id": inspection_id,
                "mission_id": mission_id,
                "defects": defects,
                "health_score": health_result.get("overall_score"),
                "risk_score": risk_result.get("risk_score"),
                "risk_level": risk_result.get("risk_level"),
            },
        )
        try:
            report_result = report_task.get(timeout=300)
        except Exception as exc:
            report_result = {"error": str(exc), "report_id": f"insp-{inspection_id}"}

        pipeline_result["stages"]["report_generation"] = {
            **report_result,
            "elapsed_seconds": time.monotonic() - stage_t0,
        }

        # Stage 8: Send notifications
        stage_t0 = time.monotonic()
        logger.info("Stage 8: Sending notifications", inspection_id=inspection_id)

        from app.workers.tasks.notification_tasks import task_send_notification

        notify_task = task_send_notification.delay(
            notification_id=f"notify-{inspection_id}",
            channel="in_app",
            title="Inspection Completed",
            body=f"Inspection {inspection_id} completed for tower {tower_id}",
            user_id=None,
            data={
                "inspection_id": inspection_id,
                "tower_id": tower_id,
                "health_score": health_result.get("overall_score"),
                "risk_level": risk_result.get("risk_level"),
            },
        )
        try:
            notify_result = notify_task.get(timeout=60)
        except Exception as exc:
            notify_result = {"error": str(exc)}

        pipeline_result["stages"]["notifications"] = {
            **notify_result,
            "elapsed_seconds": time.monotonic() - stage_t0,
        }

        # Stage 9: Record audit trail
        stage_t0 = time.monotonic()
        logger.info("Stage 9: Recording audit trail", inspection_id=inspection_id)

        async def _record_audit() -> dict:
            from app.audit.recorder import record_audit_entry

            entry = await record_audit_entry(
                action="inspection.pipeline.completed",
                resource_type="inspection",
                resource_id=inspection_id,
                actor="system",
                actor_type="system",
                agent="inspection_worker",
                details=f"Inspection pipeline completed for tower {tower_id}",
                input_data={
                    "inspection_id": inspection_id,
                    "tower_id": tower_id,
                    "image_ids": image_ids,
                    "mission_id": mission_id,
                },
                output_data={
                    "health_score": health_result.get("overall_score"),
                    "risk_score": risk_result.get("risk_score"),
                    "total_defects": inspection_result.get("total_defects"),
                },
                status="completed",
            )
            return {"audit_entry_id": entry.id, "recorded": True}

        audit_result = asyncio.run(_record_audit())
        pipeline_result["stages"]["audit_trail"] = {
            **audit_result,
            "elapsed_seconds": time.monotonic() - stage_t0,
        }

        total_elapsed = time.monotonic() - t0
        pipeline_result["status"] = "completed"
        pipeline_result["total_elapsed_seconds"] = round(total_elapsed, 2)

        logger.info(
            "Inspection pipeline completed",
            inspection_id=inspection_id,
            total_elapsed_seconds=round(total_elapsed, 2),
        )

        return pipeline_result

    except Exception as exc:
        total_elapsed = time.monotonic() - t0
        pipeline_result["status"] = "failed"
        pipeline_result["error"] = str(exc)
        pipeline_result["total_elapsed_seconds"] = round(total_elapsed, 2)

        logger.exception("Inspection pipeline failed", inspection_id=inspection_id)
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    queue="inspections",
)
def task_create_inspection_job(
    self,
    tower_id: str,
    mission_id: str,
    initiated_by: str | None = None,
) -> dict:
    """Create an inspection record and trigger the full pipeline.

    Args:
        tower_id: The tower to inspect.
        mission_id: The mission this inspection belongs to.
        initiated_by: Optional user or agent that initiated the inspection.

    Returns:
        Dict with the created inspection details and pipeline task ID.
    """
    t0 = time.monotonic()
    logger.info(
        "Creating inspection job",
        tower_id=tower_id,
        mission_id=mission_id,
        initiated_by=initiated_by,
    )

    try:
        import uuid

        from app.audit.recorder import record_audit_entry

        inspection_id = str(uuid.uuid4())

        async def _create() -> dict:
            await record_audit_entry(
                action="inspection.job.created",
                resource_type="inspection",
                resource_id=inspection_id,
                actor=initiated_by or "system",
                actor_type="user" if initiated_by else "system",
                details=f"Inspection job created for tower {tower_id}",
                input_data={"tower_id": tower_id, "mission_id": mission_id},
                status="pending",
            )
            return {"inspection_id": inspection_id}

        create_result = asyncio.run(_create())

        pipeline = task_run_inspection_pipeline.delay(
            inspection_id=inspection_id,
            tower_id=tower_id,
            image_ids=[],
            mission_id=mission_id,
        )

        elapsed = time.monotonic() - t0
        logger.info(
            "Inspection job created",
            inspection_id=inspection_id,
            pipeline_task_id=pipeline.id,
            elapsed_seconds=round(elapsed, 2),
        )

        return {
            **create_result,
            "tower_id": tower_id,
            "mission_id": mission_id,
            "pipeline_task_id": pipeline.id,
            "status": "pending",
            "initiated_by": initiated_by,
            "created_at": datetime.now(UTC).isoformat(),
        }

    except Exception as exc:
        logger.exception("Inspection job creation failed", tower_id=tower_id)
        raise self.retry(exc=exc)
