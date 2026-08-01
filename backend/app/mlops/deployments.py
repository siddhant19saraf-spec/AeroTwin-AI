"""Deployment service — stable, canary, and A-B routing for production models."""

import builtins
from datetime import UTC, datetime
from hashlib import sha256
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException
from app.mlops.constants import DEPLOYMENT_STRATEGIES
from app.mlops.registry import ModelRegistryService
from app.mlops.schemas import DeploymentCreate
from app.models.mlops import MLModel, ModelDeployment


class DeploymentService:
    """Controls which model versions serve production traffic."""

    def __init__(self) -> None:
        self._registry = ModelRegistryService()

    async def deploy(self, session: AsyncSession, data: DeploymentCreate) -> ModelDeployment:
        if data.strategy not in DEPLOYMENT_STRATEGIES:
            raise AppException(
                status_code=400,
                code="ML_INVALID_STRATEGY",
                detail=f"Strategy must be one of: {', '.join(DEPLOYMENT_STRATEGIES)}.",
            )
        if data.traffic_percentage <= 0 or data.traffic_percentage > 100:
            raise AppException(status_code=400, code="ML_INVALID_TRAFFIC", detail="Traffic must be in (0, 100].")
        model = await self._registry.get(session, data.model_id)

        if data.strategy == "stable":
            if model.state not in ("staging", "production"):
                raise AppException(
                    status_code=409,
                    code="ML_MODEL_NOT_DEPLOYABLE",
                    detail=f"Only 'staging' or 'production' models can be deployed; model is '{model.state}'.",
                )
            existing = await self._active(session, model.id)
            if existing and existing.strategy == "stable":
                existing.traffic_percentage = 100
                await session.flush()
                return existing
            deployment = ModelDeployment(
                model_id=model.id,
                model_version=model.version,
                environment=data.environment,
                strategy="stable",
                traffic_percentage=100,
                is_active=True,
                deployed_by=data.deployed_by,
            )
            session.add(deployment)
            if model.state == "staging":
                await self._registry.change_state(session, model.id, "production")
            await session.flush()
            return deployment

        # Canary / A-B: the candidate stays in staging and routes a fraction
        # of traffic against the current production baseline.
        if model.state != "staging":
            raise AppException(
                status_code=409,
                code="ML_CANARY_REQUIRES_STAGING",
                detail=f"Canary/A-B deployment requires a 'staging' model; model is '{model.state}'.",
            )
        baseline = await self._registry.list(session, family=model.family, state="production")
        if not baseline:
            raise AppException(
                status_code=409,
                code="ML_NO_PRODUCTION_BASELINE",
                detail=f"No production baseline model exists for family '{model.family}'.",
            )
        existing = await self._active(session, model.id)
        if existing and existing.strategy == data.strategy:
            existing.traffic_percentage = data.traffic_percentage
            await session.flush()
            return existing
        deployment = ModelDeployment(
            model_id=model.id,
            model_version=model.version,
            environment=data.environment,
            strategy=data.strategy,
            traffic_percentage=data.traffic_percentage,
            is_active=True,
            deployed_by=data.deployed_by,
        )
        session.add(deployment)
        await session.flush()
        return deployment

    async def _active(self, session: AsyncSession, model_id: UUID) -> ModelDeployment | None:
        stmt = select(ModelDeployment).where(
            ModelDeployment.model_id == model_id, ModelDeployment.is_active.is_(True)
        )
        return (await session.execute(stmt)).scalars().first()

    async def deactivate(self, session: AsyncSession, deployment_id: UUID) -> ModelDeployment:
        deployment = await session.get(ModelDeployment, deployment_id)
        if not deployment:
            raise AppException(status_code=404, code="ML_DEPLOYMENT_NOT_FOUND", detail="Deployment not found.")
        if deployment.is_active:
            deployment.is_active = False
            deployment.deactivated_at = datetime.now(UTC)
            await session.flush()
        return deployment

    async def list(self, session: AsyncSession, environment: str | None = None, active_only: bool = False) -> list[ModelDeployment]:
        stmt = select(ModelDeployment)
        if environment:
            stmt = stmt.where(ModelDeployment.environment == environment)
        if active_only:
            stmt = stmt.where(ModelDeployment.is_active.is_(True))
        stmt = stmt.order_by(ModelDeployment.created_at.desc())
        return list((await session.execute(stmt)).scalars().all())

    async def resolve_model(self, session: AsyncSession, family: str, routing_key: str | None = None) -> dict:
        """Resolve the model to serve a request.

        Stable strategy: the newest production model of the family.
        Canary/A-B: an active canary deployment on a staging model of the
        same family splits traffic_percentage of requests (hash-routed by
        routing_key) to the canary version; the rest goes to the baseline.
        """
        models = await self._registry.list(session, family=family, state="production")
        if not models:
            raise AppException(
                status_code=404, code="ML_NO_PRODUCTION_MODEL",
                detail=f"No production model for family '{family}'.",
            )
        baseline = sorted(models, key=lambda m: m.version)[-1]

        stmt = select(ModelDeployment).where(
            ModelDeployment.is_active.is_(True),
            ModelDeployment.strategy.in_(("canary", "ab")),
        )
        for dep in (await session.execute(stmt)).scalars().all():
            candidate = await session.get(MLModel, dep.model_id)
            if candidate and candidate.family == family and candidate.state == "staging":
                return self._route(baseline, candidate, dep.strategy, dep.traffic_percentage, routing_key)

        return self._route(baseline, None, "stable", 100, routing_key)

    def _route(
        self,
        model: MLModel,
        canary_model: MLModel | None,
        strategy: str,
        traffic_percentage: int,
        routing_key: str | None,
    ) -> dict:
        is_canary = canary_model is not None and strategy in ("canary", "ab") and traffic_percentage < 100
        if is_canary and routing_key is not None:
            bucket = int(sha256(routing_key.encode("utf-8")).hexdigest(), 16) % 100
            use_canary = bucket < traffic_percentage
            served = canary_model if use_canary else model
            return {
                "model": served.name,
                "model_id": str(served.id),
                "version": served.version,
                "strategy": strategy,
                "traffic_percentage": traffic_percentage,
                "routed_to_canary": use_canary,
                "serving_version": served.version,
            }
        return {
            "model": model.name,
            "model_id": str(model.id),
            "version": model.version,
            "strategy": strategy,
            "traffic_percentage": traffic_percentage,
            "routed_to_canary": False,
            "serving_version": model.version,
        }

    async def deployment_history(self, session: AsyncSession, model_id: UUID) -> builtins.list[ModelDeployment]:
        stmt = (
            select(ModelDeployment)
            .where(ModelDeployment.model_id == model_id)
            .order_by(ModelDeployment.created_at.desc())
        )
        return list((await session.execute(stmt)).scalars().all())
