"""Add MLOps tables — model registry, datasets, training, deployments, monitoring.

Revision ID: 0007
Revises: 0006
Create Date: 2026-07-31
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _uuid_fk() -> sa.UUID:
    return sa.dialects.postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "ml_datasets",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("dataset_type", sa.String(40), nullable=False),
        sa.Column("version", sa.String(40), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("total_examples", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("splits", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("class_distribution", sa.JSON(), nullable=True),
        sa.Column("storage_uri", sa.String(500), nullable=True),
        sa.Column("checksum", sa.String(128), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_by", sa.String(120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", "version", name="uq_ml_datasets_name_version"),
    )
    op.create_index("ix_ml_datasets_name", "ml_datasets", ["name"])
    op.create_index("ix_ml_datasets_dataset_type", "ml_datasets", ["dataset_type"])

    op.create_table(
        "training_jobs",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("model_name", sa.String(120), nullable=False),
        sa.Column("algorithm", sa.String(40), nullable=False),
        sa.Column("dataset_id", _uuid_fk(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("hyperparameters", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("metrics", sa.JSON(), nullable=True),
        sa.Column("feature_importance", sa.JSON(), nullable=True),
        sa.Column("artifact_uri", sa.String(500), nullable=True),
        sa.Column("model_version", sa.String(40), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("created_by", sa.String(120), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["dataset_id"], ["ml_datasets.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_training_jobs_model_name", "training_jobs", ["model_name"])
    op.create_index("ix_training_jobs_status", "training_jobs", ["status"])

    op.create_table(
        "ml_models",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("family", sa.String(30), nullable=False),
        sa.Column("task_type", sa.String(60), nullable=False),
        sa.Column("framework", sa.String(40), nullable=False),
        sa.Column("version", sa.String(40), nullable=False),
        sa.Column("state", sa.String(20), nullable=False, server_default="experimental"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("artifact_uri", sa.String(500), nullable=True),
        sa.Column("metrics", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("hyperparameters", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("feature_importance", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("input_schema", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("output_schema", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("evaluation_summary", sa.JSON(), nullable=True),
        sa.Column("parent_version", sa.String(40), nullable=True),
        sa.Column("training_job_id", _uuid_fk(), nullable=True),
        sa.Column("dataset_id", _uuid_fk(), nullable=True),
        sa.Column("created_by", sa.String(120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["dataset_id"], ["ml_datasets.id"]),
        sa.ForeignKeyConstraint(["training_job_id"], ["training_jobs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", "version", name="uq_ml_models_name_version"),
    )
    op.create_index("ix_ml_models_name", "ml_models", ["name"])
    op.create_index("ix_ml_models_family", "ml_models", ["family"])
    op.create_index("ix_ml_models_state", "ml_models", ["state"])

    op.create_table(
        "ml_model_deployments",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("model_id", _uuid_fk(), nullable=False),
        sa.Column("model_version", sa.String(40), nullable=False),
        sa.Column("environment", sa.String(20), nullable=False, server_default="production"),
        sa.Column("strategy", sa.String(20), nullable=False, server_default="stable"),
        sa.Column("traffic_percentage", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("deployed_by", sa.String(120), nullable=True),
        sa.Column("deactivated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["model_id"], ["ml_models.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ml_model_deployments_model_id", "ml_model_deployments", ["model_id"])
    op.create_index("ix_ml_model_deployments_environment", "ml_model_deployments", ["environment"])
    op.create_index("ix_ml_model_deployments_is_active", "ml_model_deployments", ["is_active"])

    op.create_table(
        "ml_prediction_metrics",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("model_id", _uuid_fk(), nullable=False),
        sa.Column("model_version", sa.String(40), nullable=False),
        sa.Column("metric_type", sa.String(30), nullable=False),
        sa.Column("metric_name", sa.String(120), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("threshold", sa.Float(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="ok"),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("window_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["model_id"], ["ml_models.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ml_prediction_metrics_model_id", "ml_prediction_metrics", ["model_id"])
    op.create_index("ix_ml_prediction_metrics_metric_type", "ml_prediction_metrics", ["metric_type"])

    op.create_table(
        "ml_prediction_feedback",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("model_id", _uuid_fk(), nullable=True),
        sa.Column("model_version", sa.String(40), nullable=True),
        sa.Column("prediction_id", sa.String(120), nullable=True),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("is_correct", sa.Boolean(), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(120), nullable=True),
        sa.Column("resolved", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["model_id"], ["ml_models.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ml_prediction_feedback_model_id", "ml_prediction_feedback", ["model_id"])
    op.create_index("ix_ml_prediction_feedback_prediction_id", "ml_prediction_feedback", ["prediction_id"])

    op.create_table(
        "ml_model_explanations",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("model_id", _uuid_fk(), nullable=True),
        sa.Column("model_version", sa.String(40), nullable=True),
        sa.Column("prediction_id", sa.String(120), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("feature_importance", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("input_snapshot", sa.JSON(), nullable=True),
        sa.Column("prediction_output", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["model_id"], ["ml_models.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ml_model_explanations_model_id", "ml_model_explanations", ["model_id"])
    op.create_index("ix_ml_model_explanations_prediction_id", "ml_model_explanations", ["prediction_id"])


def downgrade() -> None:
    op.drop_table("ml_model_explanations")
    op.drop_table("ml_prediction_feedback")
    op.drop_table("ml_prediction_metrics")
    op.drop_table("ml_model_deployments")
    op.drop_table("ml_models")
    op.drop_table("training_jobs")
    op.drop_table("ml_datasets")
