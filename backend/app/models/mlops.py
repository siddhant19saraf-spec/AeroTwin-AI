"""MLOps ORM models — model registry, datasets, training, deployments, monitoring, feedback.

Phase D13: Enterprise AI lifecycle management.

Tables:
- ml_models: registry entries; one row per (name, version).
- ml_datasets: versioned datasets with train/validation/test splits.
- ml_training_jobs: training pipeline runs.
- ml_model_deployments: stable / canary / A-B routing targets.
- ml_prediction_metrics: monitoring window metrics + drift detections.
- ml_prediction_feedback: human feedback loop entries.
- ml_model_explanations: explainability records (confidence, importance, reasoning).
"""

from datetime import datetime
from uuid import UUID as PyUUID

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class MLModel(Base, UUIDMixin, TimestampMixin):
    """A registered model version (model registry entry)."""

    __tablename__ = "ml_models"
    __table_args__ = (UniqueConstraint("name", "version", name="uq_ml_models_name_version"),)

    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    family: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True,
        comment="vision | prediction | classification | other",
    )
    task_type: Mapped[str] = mapped_column(
        String(60), nullable=False,
        comment="e.g. object_detection, failure_probability, rul",
    )
    framework: Mapped[str] = mapped_column(String(40), nullable=False)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    state: Mapped[str] = mapped_column(
        String(20), nullable=False, default="experimental", index=True,
        comment="experimental | staging | production | deprecated | archived",
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    artifact_uri: Mapped[str | None] = mapped_column(String(500), nullable=True)
    metrics: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    hyperparameters: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    feature_importance: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    input_schema: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    output_schema: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    evaluation_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    parent_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    training_job_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("training_jobs.id"), nullable=True
    )
    dataset_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ml_datasets.id"), nullable=True
    )
    created_by: Mapped[str | None] = mapped_column(String(120), nullable=True)


class MLDataset(Base, UUIDMixin, TimestampMixin):
    """A versioned dataset with train/validation/test splits."""

    __tablename__ = "ml_datasets"
    __table_args__ = (UniqueConstraint("name", "version", name="uq_ml_datasets_name_version"),)

    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    dataset_type: Mapped[str] = mapped_column(
        String(40), nullable=False, index=True,
        comment="inspection_images | annotated_images | telemetry | maintenance_history | twin_snapshots | other",
    )
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_examples: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    splits: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    class_distribution: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    storage_uri: Mapped[str | None] = mapped_column(String(500), nullable=True)
    checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="draft",
        comment="draft | ready | archived",
    )
    created_by: Mapped[str | None] = mapped_column(String(120), nullable=True)


class TrainingJob(Base, UUIDMixin, TimestampMixin):
    """A training pipeline run."""

    __tablename__ = "training_jobs"

    model_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    algorithm: Mapped[str] = mapped_column(String(40), nullable=False)
    dataset_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ml_datasets.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="queued", index=True,
        comment="queued | running | succeeded | failed | cancelled",
    )
    hyperparameters: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    feature_importance: Mapped[list | None] = mapped_column(JSON, nullable=True)
    artifact_uri: Mapped[str | None] = mapped_column(String(500), nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ModelDeployment(Base, UUIDMixin, TimestampMixin):
    """A deployment target for a model version (stable / canary / A-B)."""

    __tablename__ = "ml_model_deployments"

    model_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ml_models.id"), nullable=False, index=True
    )
    model_version: Mapped[str] = mapped_column(String(40), nullable=False)
    environment: Mapped[str] = mapped_column(
        String(20), nullable=False, default="production", index=True
    )
    strategy: Mapped[str] = mapped_column(
        String(20), nullable=False, default="stable",
        comment="stable | canary | ab",
    )
    traffic_percentage: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    deployed_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PredictionMetric(Base, UUIDMixin, TimestampMixin):
    """A monitoring window metric or drift detection result."""

    __tablename__ = "ml_prediction_metrics"

    model_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ml_models.id"), nullable=False, index=True
    )
    model_version: Mapped[str] = mapped_column(String(40), nullable=False)
    metric_type: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True,
        comment="accuracy_drop | concept_drift | data_drift | prediction_drift | latency | inference_error",
    )
    metric_name: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="ok", comment="ok | warning | critical"
    )
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    window_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PredictionFeedback(Base, UUIDMixin, TimestampMixin):
    """Human feedback on a model prediction (feedback loop)."""

    __tablename__ = "ml_prediction_feedback"

    model_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ml_models.id"), nullable=True, index=True
    )
    model_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    prediction_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    resolved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class ModelExplanation(Base, UUIDMixin, TimestampMixin):
    """Explainability record: confidence, feature importance, reasoning."""

    __tablename__ = "ml_model_explanations"

    model_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ml_models.id"), nullable=True, index=True
    )
    model_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    prediction_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    feature_importance: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    input_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    prediction_output: Mapped[dict | None] = mapped_column(JSON, nullable=True)
