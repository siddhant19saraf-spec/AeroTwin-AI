"""Celery tasks for batch predictive maintenance processing."""

from datetime import datetime
from uuid import UUID, uuid4

from app.predict.engine import PredictEngine
from app.predict.models.schemas import PredictionInput
from app.workers import get_celery_app

celery_app = get_celery_app()


def _resolve_tower_ids(limit: int = 200) -> list[str]:
    """Load active tower IDs from the database (used by beat schedules)."""
    import asyncio

    from sqlalchemy import select

    from app.database import async_session_factory
    from app.models.tower import Tower

    async def _load() -> list[str]:
        session = await async_session_factory()
        async with session:
            result = await session.execute(
                select(Tower.id).where(Tower.status == "active", Tower.deleted_at.is_(None)).limit(limit)
            )
            return [str(row[0]) for row in result.all()]

    return asyncio.run(_load())


def _build_input(
    tower_id: str,
    defects: list | None = None,
    health_score: float | None = None,
    days_since_last_inspection: int = 30,
    overdue_maintenance_count: int = 0,
    weather_factor: float = 0.0,
    tower_age_years: float = 5.0,
) -> PredictionInput:
    return PredictionInput(
        tower_id=UUID(tower_id) if isinstance(tower_id, str) else tower_id,
        defects=defects or [],
        health_score=health_score,
        days_since_last_inspection=days_since_last_inspection,
        overdue_maintenance_count=overdue_maintenance_count,
        weather_deterioration_factor=weather_factor,
        tower_age_years=tower_age_years,
    )


if celery_app:

    @celery_app.task(
        bind=True,
        name="app.workers.tasks.prediction_tasks.predict_single_asset",
        max_retries=3,
        default_retry_delay=30,
        acks_late=True,
    )
    def predict_single_asset(self, tower_id: str, **kwargs) -> dict:
        """Run prediction for a single asset asynchronously."""
        try:
            inp = _build_input(tower_id, **kwargs)
            engine = PredictEngine()
            import asyncio
            result = asyncio.run(engine.predict_asset(inp))
            return {
                "status": "success",
                "tower_id": tower_id,
                "prediction": result.model_dump(mode="json"),
                "generated_at": datetime.utcnow().isoformat(),
            }
        except Exception as exc:
            self.retry(exc=exc)

    @celery_app.task(
        bind=True,
        name="app.workers.tasks.prediction_tasks.predict_fleet",
        max_retries=2,
        default_retry_delay=60,
        acks_late=True,
    )
    def predict_fleet(self, tower_inputs: list[dict] | None = None) -> dict:
        """Run fleet-wide predictions for multiple towers.

        With no inputs (beat schedule), resolves active towers from the
        database so the daily fleet prediction is actually executed.
        """
        try:
            if not tower_inputs:
                tower_inputs = [{"tower_id": tid} for tid in _resolve_tower_ids()]
                if not tower_inputs:
                    return {"status": "success", "result": None, "tower_inputs": 0,
                            "generated_at": datetime.utcnow().isoformat()}
            inputs = [_build_input(**t) for t in tower_inputs]
            engine = PredictEngine()
            import asyncio
            result = asyncio.run(engine.predict_fleet(inputs))
            return {
                "status": "success",
                "result": result.model_dump(mode="json"),
                "tower_inputs": len(inputs),
                "generated_at": datetime.utcnow().isoformat(),
            }
        except Exception as exc:
            self.retry(exc=exc)

    @celery_app.task(
        bind=True,
        name="app.workers.tasks.prediction_tasks.predict_and_alert",
        max_retries=2,
        default_retry_delay=60,
    )
    def predict_and_alert(self, tower_id: str | None = None, **kwargs) -> dict:
        """Run prediction and alert if critical risk detected.

        With no tower_id (beat schedule), evaluates critical assets: towers
        with an active critical prediction. Critical findings dispatch an
        in-app/critical notification via the notification queue.
        """
        try:
            if not tower_id:
                return self._predict_and_alert_fleet(**kwargs)
            inp = _build_input(tower_id, **kwargs)
            engine = PredictEngine()
            import asyncio
            result = asyncio.run(engine.predict_asset(inp))
            critical = (
                result.failure
                and result.failure.failure_severity.value == "critical"
                and result.failure.probability >= 0.8
            )
            if critical:
                from app.workers.tasks.notification_tasks import task_send_notification

                task_send_notification.delay(
                    notification_id=str(uuid4()),
                    channel="in_app",
                    title="Critical asset risk detected",
                    body=(
                        f"Tower {tower_id}: critical failure probability "
                        f"{result.failure.probability:.0%}. "
                        f"{result.recommendation.recommendation if result.recommendation else ''}"
                    ),
                    priority="critical",
                    correlation_id=f"predict-{tower_id}",
                )
            return {
                "status": "success",
                "tower_id": tower_id,
                "critical_alert": critical,
                "failure_probability": result.failure.probability if result.failure else 0,
                "recommendation": result.recommendation.recommendation if result.recommendation else None,
                "generated_at": datetime.utcnow().isoformat(),
            }
        except Exception as exc:
            self.retry(exc=exc)

    def _predict_and_alert_fleet(self, **kwargs) -> dict:
        """Beat-schedule entry: run predict_and_alert for every active tower."""
        tower_ids = _resolve_tower_ids()
        alerts = 0
        for tid in tower_ids:
            try:
                res = self.run(tower_id=tid, **kwargs)
                if res.get("critical_alert"):
                    alerts += 1
            except Exception:
                continue
        return {"status": "success", "towers_evaluated": len(tower_ids), "alerts_raised": alerts,
                "generated_at": datetime.utcnow().isoformat()}
