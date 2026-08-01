"""MLOps API schemas — request/response models for the lifecycle endpoints."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ModelOut(BaseModel):
    """A model registry entry."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    family: str
    task_type: str
    framework: str
    version: str
    state: str
    description: str | None = None
    artifact_uri: str | None = None
    metrics: dict
    hyperparameters: dict
    feature_importance: list
    input_schema: dict
    output_schema: dict
    evaluation_summary: dict | None = None
    parent_version: str | None = None
    training_job_id: UUID | None = None
    dataset_id: UUID | None = None
    created_by: str | None = None
    created_at: datetime
    updated_at: datetime


class ModelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    family: str
    task_type: str
    framework: str
    version: str | None = None
    description: str | None = None
    artifact_uri: str | None = None
    metrics: dict = Field(default_factory=dict)
    hyperparameters: dict = Field(default_factory=dict)
    feature_importance: list = Field(default_factory=list)
    input_schema: dict = Field(default_factory=dict)
    output_schema: dict = Field(default_factory=dict)
    parent_version: str | None = None
    training_job_id: UUID | None = None
    dataset_id: UUID | None = None


class ModelStateUpdate(BaseModel):
    state: str


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    dataset_type: str
    version: str
    description: str | None = None
    total_examples: int
    splits: dict
    class_distribution: dict | None = None
    storage_uri: str | None = None
    checksum: str | None = None
    status: str
    created_by: str | None = None
    created_at: datetime
    updated_at: datetime


class DatasetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    dataset_type: str
    version: str | None = None
    description: str | None = None
    total_examples: int = Field(default=0, ge=0)
    splits: dict = Field(default_factory=dict)
    class_distribution: dict | None = None
    storage_uri: str | None = None
    checksum: str | None = None


class TrainingJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model_name: str
    algorithm: str
    dataset_id: UUID | None = None
    status: str
    hyperparameters: dict
    metrics: dict | None = None
    feature_importance: list | None = None
    artifact_uri: str | None = None
    model_version: str | None = None
    error_message: str | None = None
    duration_seconds: float | None = None
    created_by: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class TrainingJobCreate(BaseModel):
    model_name: str = Field(min_length=1, max_length=120)
    algorithm: str
    dataset_id: UUID
    hyperparameters: dict = Field(default_factory=dict)
    created_by: str | None = None


class DeploymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model_id: UUID
    model_version: str
    environment: str
    strategy: str
    traffic_percentage: int
    is_active: bool
    deployed_by: str | None = None
    deactivated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class DeploymentCreate(BaseModel):
    model_id: UUID
    environment: str = "production"
    strategy: str = "stable"
    traffic_percentage: int = Field(default=100, ge=0, le=100)
    deployed_by: str | None = None


class MetricOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model_id: UUID
    model_version: str
    metric_type: str
    metric_name: str
    value: float
    threshold: float | None = None
    status: str
    details: dict | None = None
    window_start: datetime
    window_end: datetime
    created_at: datetime


class FeedbackCreate(BaseModel):
    model_id: UUID | None = None
    model_version: str | None = None
    prediction_id: str | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    is_correct: bool | None = None
    comment: str | None = None


class FeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model_id: UUID | None = None
    model_version: str | None = None
    prediction_id: str | None = None
    rating: int | None = None
    is_correct: bool | None = None
    comment: str | None = None
    created_by: str | None = None
    resolved: bool
    created_at: datetime


class ExplanationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model_id: UUID | None = None
    model_version: str | None = None
    prediction_id: str | None = None
    confidence: float | None = None
    feature_importance: dict
    reasoning: str | None = None
    input_snapshot: dict | None = None
    prediction_output: dict | None = None
    created_at: datetime


class DriftReport(BaseModel):
    model_id: UUID
    model_version: str
    checked_at: datetime
    data_drift: float | None = None
    data_drift_status: str = "ok"
    prediction_drift: float | None = None
    prediction_drift_status: str = "ok"
    accuracy_drop: float | None = None
    accuracy_drop_status: str = "ok"
    latency: float | None = None
    latency_status: str = "ok"
    error_rate: float | None = None
    error_rate_status: str = "ok"
    overall_status: str = "ok"
    findings: list[dict] = Field(default_factory=list)


class ModelCompareOut(BaseModel):
    model_id_a: UUID
    model_id_b: UUID
    verdict: str
    differences: list[dict] = Field(default_factory=list)
