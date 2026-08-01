"""Dataset management service — versioned datasets with train/val/test splits."""

import hashlib
import json
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException
from app.mlops.constants import DATASET_STATUSES, DATASET_TYPES
from app.mlops.schemas import DatasetCreate
from app.models.mlops import MLDataset

VALID_SPLIT_KEYS = ("train", "validation", "test")


class DatasetService:
    """Versioned dataset lifecycle: create, split, validate, archive."""

    async def create(self, session: AsyncSession, data: DatasetCreate, created_by: str | None = None) -> MLDataset:
        if data.dataset_type not in DATASET_TYPES:
            raise AppException(
                status_code=400,
                code="ML_INVALID_DATASET_TYPE",
                detail=f"Dataset type must be one of: {', '.join(DATASET_TYPES)}.",
            )
        splits = await self._normalize_splits(data.splits)
        version = data.version or await self.next_version(session, data.name)
        duplicate = await self._get(session, data.name, version)
        if duplicate:
            raise AppException(
                status_code=409,
                code="ML_DATASET_EXISTS",
                detail=f"Dataset {data.name}:{version} already exists.",
            )
        checksum = data.checksum or self._compute_checksum(data)
        dataset = MLDataset(
            name=data.name,
            dataset_type=data.dataset_type,
            version=version,
            description=data.description,
            total_examples=data.total_examples,
            splits=splits,
            class_distribution=data.class_distribution,
            storage_uri=data.storage_uri,
            checksum=checksum,
            status="draft",
            created_by=created_by,
        )
        session.add(dataset)
        await session.flush()
        return dataset

    async def _normalize_splits(self, splits: dict) -> dict:
        if not splits:
            return {"train": 0.8, "validation": 0.1, "test": 0.1}
        unknown = set(splits) - set(VALID_SPLIT_KEYS)
        if unknown:
            raise AppException(
                status_code=400,
                code="ML_INVALID_SPLIT_KEYS",
                detail=f"Split keys must be a subset of {VALID_SPLIT_KEYS}; got {sorted(unknown)}.",
            )
        total = sum(float(v) for v in splits.values())
        if total <= 0 or total > 1.001:
            raise AppException(
                status_code=400,
                code="ML_INVALID_SPLITS",
                detail="Split fractions must be positive and sum to at most 1.0.",
            )
        return {k: round(float(v), 4) for k, v in splits.items()}

    @staticmethod
    def _compute_checksum(data: DatasetCreate) -> str:
        payload = json.dumps(
            {
                "name": data.name,
                "dataset_type": data.dataset_type,
                "total_examples": data.total_examples,
                "splits": data.splits,
                "class_distribution": data.class_distribution,
            },
            sort_keys=True,
            default=str,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    async def next_version(self, session: AsyncSession, name: str) -> str:
        rows = (
            await session.execute(select(MLDataset.version).where(MLDataset.name == name))
        ).scalars().all()
        nums = []
        for v in rows:
            parts = str(v).split(".")
            parsed = [int(p) for p in parts if p.isdigit()][:3]
            if len(parsed) == 3:
                nums.append(parsed)
        if not nums:
            return "1.0.0"
        latest = max(nums)
        return f"{latest[0]}.{latest[1]}.{latest[2] + 1}"

    async def _get(self, session: AsyncSession, name: str, version: str) -> MLDataset | None:
        stmt = select(MLDataset).where(MLDataset.name == name, MLDataset.version == version)
        return (await session.execute(stmt)).scalars().first()

    async def get(self, session: AsyncSession, dataset_id: UUID) -> MLDataset:
        dataset = await session.get(MLDataset, dataset_id)
        if not dataset:
            raise AppException(status_code=404, code="ML_DATASET_NOT_FOUND", detail="Dataset not found.")
        return dataset

    async def list(
        self,
        session: AsyncSession,
        dataset_type: str | None = None,
        status: str | None = None,
    ) -> list[MLDataset]:
        stmt = select(MLDataset)
        if dataset_type:
            if dataset_type not in DATASET_TYPES:
                raise AppException(status_code=400, code="ML_INVALID_DATASET_TYPE", detail="Invalid dataset type.")
            stmt = stmt.where(MLDataset.dataset_type == dataset_type)
        if status:
            if status not in DATASET_STATUSES:
                raise AppException(status_code=400, code="ML_INVALID_DATASET_STATUS", detail="Invalid dataset status.")
            stmt = stmt.where(MLDataset.status == status)
        stmt = stmt.order_by(MLDataset.created_at.desc())
        return list((await session.execute(stmt)).scalars().all())

    async def set_status(self, session: AsyncSession, dataset_id: UUID, status: str) -> MLDataset:
        if status not in DATASET_STATUSES:
            raise AppException(
                status_code=400,
                code="ML_INVALID_DATASET_STATUS",
                detail=f"Dataset status must be one of: {', '.join(DATASET_STATUSES)}.",
            )
        dataset = await self.get(session, dataset_id)
        dataset.status = status
        await session.flush()
        return dataset

    async def add_examples(self, session: AsyncSession, dataset_id: UUID, count: int) -> MLDataset:
        dataset = await self.get(session, dataset_id)
        dataset.total_examples += max(0, count)
        await session.flush()
        return dataset
