"""Model registry service — versioned model lifecycle with rollback.

Persistence layer for the enterprise model registry. Manages (name, version)
entries through the lifecycle experimental -> staging -> production ->
deprecated -> archived, enforces valid transitions, and supports rollback
to the previous production version of a model family.
"""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException
from app.mlops.constants import (
    ALLOWED_STATE_TRANSITIONS,
    MODEL_FAMILIES,
    MODEL_STATES,
)
from app.mlops.schemas import ModelCreate
from app.models.mlops import MLModel


def validate_family(family: str) -> str:
    if family not in MODEL_FAMILIES:
        raise AppException(
            status_code=400,
            code="ML_INVALID_FAMILY",
            detail=f"Model family must be one of: {', '.join(MODEL_FAMILIES)}.",
        )
    return family


def validate_state(state: str) -> str:
    if state not in MODEL_STATES:
        raise AppException(
            status_code=400,
            code="ML_INVALID_STATE",
            detail=f"Model state must be one of: {', '.join(MODEL_STATES)}.",
        )
    return state


class ModelRegistryService:
    """Registry of versioned ML model artifacts with state machine + rollback."""

    async def register(self, session: AsyncSession, data: ModelCreate, created_by: str | None = None) -> MLModel:
        validate_family(data.family)
        if data.version:
            existing = await self._get(session, data.name, data.version)
            if existing:
                raise AppException(
                    status_code=409,
                    code="ML_MODEL_EXISTS",
                    detail=f"Model {data.name}:{data.version} is already registered.",
                )
        version = data.version or await self.next_version(session, data.name)
        model = MLModel(
            name=data.name,
            family=data.family,
            task_type=data.task_type,
            framework=data.framework,
            version=version,
            state="experimental",
            description=data.description,
            artifact_uri=data.artifact_uri,
            metrics=data.metrics or {},
            hyperparameters=data.hyperparameters or {},
            feature_importance=data.feature_importance or [],
            input_schema=data.input_schema or {},
            output_schema=data.output_schema or {},
            parent_version=data.parent_version,
            training_job_id=data.training_job_id,
            dataset_id=data.dataset_id,
            created_by=created_by,
        )
        session.add(model)
        await session.flush()
        return model

    async def next_version(self, session: AsyncSession, name: str) -> str:
        """Compute the next patch version for a model name (1.2.3 -> 1.2.4)."""
        versions = await self._versions(session, name)
        if not versions:
            return "1.0.0"
        parsed = []
        for v in versions:
            parts = str(v).split(".")
            nums = [int(p) for p in parts if p.isdigit()][:3]
            if len(nums) == 3:
                parsed.append(nums)
        if not parsed:
            return "1.0.0"
        latest = max(parsed)
        return f"{latest[0]}.{latest[1]}.{latest[2] + 1}"

    async def _versions(self, session: AsyncSession, name: str) -> list[str]:
        rows = (await session.execute(select(MLModel.version).where(MLModel.name == name))).scalars().all()
        return list(rows)

    async def get(self, session: AsyncSession, model_id: UUID) -> MLModel:
        model = await session.get(MLModel, model_id)
        if not model:
            raise AppException(status_code=404, code="ML_MODEL_NOT_FOUND", detail="Model not found.")
        return model

    async def get_version(self, session: AsyncSession, name: str, version: str) -> MLModel:
        model = await self._get(session, name, version)
        if not model:
            raise AppException(
                status_code=404, code="ML_MODEL_NOT_FOUND",
                detail=f"Model {name}:{version} not found.",
            )
        return model

    async def _get(self, session: AsyncSession, name: str, version: str | None) -> MLModel | None:
        stmt = select(MLModel).where(MLModel.name == name)
        if version:
            stmt = stmt.where(MLModel.version == version)
        return (await session.execute(stmt)).scalars().first()

    async def list(self, session: AsyncSession, family: str | None = None, state: str | None = None) -> list[MLModel]:
        stmt = select(MLModel)
        if family:
            validate_family(family)
            stmt = stmt.where(MLModel.family == family)
        if state:
            validate_state(state)
            stmt = stmt.where(MLModel.state == state)
        stmt = stmt.order_by(MLModel.name, MLModel.created_at.desc())
        return list((await session.execute(stmt)).scalars().all())

    async def change_state(self, session: AsyncSession, model_id: UUID, new_state: str) -> MLModel:
        validate_state(new_state)
        model = await self.get(session, model_id)
        if model.state == new_state:
            return model
        allowed = ALLOWED_STATE_TRANSITIONS.get(model.state, set())
        if new_state not in allowed:
            raise AppException(
                status_code=409,
                code="ML_INVALID_TRANSITION",
                detail=f"Cannot transition model from '{model.state}' to '{new_state}'.",
            )
        if new_state == "production":
            await self._demote_current_production(session, model.name, model_id)
        model.state = new_state
        await session.flush()
        return model

    async def _demote_current_production(self, session: AsyncSession, name: str, promoted_id: UUID) -> None:
        """Demote the current production version (except the one being promoted)."""
        stmt = select(MLModel).where(
            MLModel.name == name,
            MLModel.state == "production",
            MLModel.id != promoted_id,
        )
        for model in (await session.execute(stmt)).scalars().all():
            model.state = "deprecated"

    async def rollback(self, session: AsyncSession, model_id: UUID) -> MLModel:
        """Roll back the production model of the same family to its previous version.

        The previous production version (now deprecated) is re-promoted; the
        current production version is demoted to deprecated.
        """
        model = await self.get(session, model_id)
        if model.state != "production":
            raise AppException(
                status_code=409,
                code="ML_NOT_PRODUCTION",
                detail="Rollback requires the model to be in production state.",
            )
        stmt = (
            select(MLModel)
            .where(MLModel.name == model.name, MLModel.state == "deprecated")
            .order_by(MLModel.updated_at.desc())
        )
        previous = (await session.execute(stmt)).scalars().first()
        if not previous:
            raise AppException(
                status_code=409,
                code="ML_NO_ROLLBACK_TARGET",
                detail=f"No previous production version found for '{model.name}'.",
            )
        model.state = "deprecated"
        previous.state = "production"
        previous.updated_at = datetime.now(UTC)
        await session.flush()
        return previous
