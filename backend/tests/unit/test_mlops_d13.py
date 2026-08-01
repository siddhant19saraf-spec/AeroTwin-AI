"""Tests for Phase D13 — Enterprise AI/MLOps & Model Lifecycle.

Covers:
- Model registry: registration, versioning, state machine, rollback
- Dataset management: splits validation, versioning, checksums, status
- Training pipeline: submit/run/cancel, data validation, artifact packaging
- Deployments: stable/canary/A-B routing, determinism
- Monitoring: PSI data drift, prediction drift, accuracy drop, latency windows
- Evaluation & comparison verdicts
- Explainability records (confidence, feature importance, reasoning)
- ADK agent tools (list/request/evaluate/compare/recommend)
"""

import uuid

import pytest
from sqlalchemy import select

from app.mlops.agent_tools import (
    compare_models,
    evaluate_predictions,
    list_models,
    recommend_retraining,
    request_model,
)
from app.mlops.datasets import DatasetService
from app.mlops.deployments import DeploymentService
from app.mlops.evaluation import EvaluationService
from app.mlops.explainability import ExplainabilityService
from app.mlops.monitoring import MonitoringService
from app.mlops.registry import ModelRegistryService
from app.mlops.schemas import DatasetCreate, DeploymentCreate, ModelCreate, TrainingJobCreate
from app.mlops.training import TrainingService
from app.models.mlops import MLModel, PredictionMetric


def _model_create(name="yolo_defect_detector", family="vision", version=None, task_type=None, metrics=None,
                  feature_importance=None, **kw) -> ModelCreate:
    return ModelCreate(
        name=name,
        family=family,
        task_type=task_type or "object_detection",
        framework="ultralytics",
        version=version,
        metrics=metrics if metrics is not None else {"accuracy": 0.91, "f1": 0.87},
        feature_importance=(
            feature_importance
            if feature_importance is not None
            else [{"feature": "pixel_intensity", "importance": 0.42}]
        ),
        **kw,
    )


async def _register(session, name="yolo_defect_detector", version=None, family=None, task_type=None, **kw) -> MLModel:
    return await ModelRegistryService().register(
        session, _model_create(name=name, version=version, family=family or "vision", task_type=task_type or "object_detection", **kw)
    )


async def _ready_dataset(session, name="inspection_images_v3") -> object:
    svc = DatasetService()
    dataset = await svc.create(
        session,
        DatasetCreate(
            name=name,
            dataset_type="inspection_images",
            total_examples=1200,
            splits={"train": 0.8, "validation": 0.1, "test": 0.1},
            class_distribution={"normal": 0.8, "corrosion": 0.15, "crack": 0.05},
        ),
    )
    return await svc.set_status(session, dataset.id, "ready")


# ── Model Registry ───────────────────────────────────────────────────────


class TestModelRegistry:
    @pytest.mark.asyncio
    async def test_register_assigns_auto_version(self, db_session):
        model = await _register(db_session)
        assert model.version == "1.0.0"
        assert model.state == "experimental"

    @pytest.mark.asyncio
    async def test_register_bumps_patch_version(self, db_session):
        await _register(db_session, version="1.0.0")
        second = await _register(db_session, version=None)
        assert second.version == "1.0.1"

    @pytest.mark.asyncio
    async def test_duplicate_registration_conflicts(self, db_session):
        await _register(db_session, version="1.0.0")
        from app.exceptions import AppException

        with pytest.raises(AppException) as exc_info:
            await _register(db_session, version="1.0.0")
        assert exc_info.value.status_code == 409

    @pytest.mark.asyncio
    async def test_register_rejects_unknown_family(self, db_session):
        from app.exceptions import AppException

        with pytest.raises(AppException) as exc_info:
            await ModelRegistryService().register(
                db_session, _model_create(family="quantum")
            )
        assert exc_info.value.status_code == 400

    @pytest.mark.asyncio
    async def test_state_machine_allows_promotion(self, db_session):
        svc = ModelRegistryService()
        model = await _register(db_session)
        await svc.change_state(db_session, model.id, "staging")
        await svc.change_state(db_session, model.id, "production")
        assert model.state == "production"

    @pytest.mark.asyncio
    async def test_state_machine_rejects_invalid_transition(self, db_session):
        from app.exceptions import AppException

        svc = ModelRegistryService()
        model = await _register(db_session)
        with pytest.raises(AppException) as exc_info:
            await svc.change_state(db_session, model.id, "production")
        assert exc_info.value.status_code == 409

    @pytest.mark.asyncio
    async def test_production_promotion_demotes_previous(self, db_session):
        svc = ModelRegistryService()
        first = await _register(db_session, version="1.0.0")
        await svc.change_state(db_session, first.id, "staging")
        await svc.change_state(db_session, first.id, "production")
        second = await _register(db_session, version="1.0.1")
        await svc.change_state(db_session, second.id, "staging")
        await svc.change_state(db_session, second.id, "production")
        assert first.state == "deprecated"
        assert second.state == "production"

    @pytest.mark.asyncio
    async def test_rollback_restores_previous_production(self, db_session):
        svc = ModelRegistryService()
        first = await _register(db_session, version="1.0.0")
        await svc.change_state(db_session, first.id, "staging")
        await svc.change_state(db_session, first.id, "production")
        second = await _register(db_session, version="1.0.1")
        await svc.change_state(db_session, second.id, "staging")
        await svc.change_state(db_session, second.id, "production")
        restored = await svc.rollback(db_session, second.id)
        assert restored.id == first.id
        assert restored.state == "production"
        assert second.state == "deprecated"

    @pytest.mark.asyncio
    async def test_rollback_requires_production(self, db_session):
        from app.exceptions import AppException

        svc = ModelRegistryService()
        model = await _register(db_session)
        with pytest.raises(AppException) as exc_info:
            await svc.rollback(db_session, model.id)
        assert exc_info.value.status_code == 409

    @pytest.mark.asyncio
    async def test_list_filters_by_family_and_state(self, db_session):
        svc = ModelRegistryService()
        await _register(db_session, name="vision_model")
        await _register(db_session, name="pred_model", family="prediction", task_type="failure_probability")
        vision = await svc.list(db_session, family="vision")
        assert len(vision) == 1
        experimental = await svc.list(db_session, state="experimental")
        assert len(experimental) == 2


# ── Dataset Management ───────────────────────────────────────────────────


class TestDatasetService:
    @pytest.mark.asyncio
    async def test_create_defaults_splits_and_checksum(self, db_session):
        ds_name = f"telemetry_{uuid.uuid4().hex[:8]}"
        dataset = await DatasetService().create(
            db_session,
            DatasetCreate(name=ds_name, dataset_type="telemetry", total_examples=500),
        )
        assert dataset.version == "1.0.0"
        assert dataset.splits == {"train": 0.8, "validation": 0.1, "test": 0.1}
        assert dataset.checksum and len(dataset.checksum) == 16
        assert dataset.status == "draft"

    @pytest.mark.asyncio
    async def test_create_rejects_invalid_split_keys(self, db_session):
        from app.exceptions import AppException

        with pytest.raises(AppException) as exc_info:
            await DatasetService().create(
                db_session,
                DatasetCreate(
                    name="bad", dataset_type="telemetry",
                    splits={"train": 0.7, "bogus": 0.3},
                ),
            )
        assert exc_info.value.status_code == 400

    @pytest.mark.asyncio
    async def test_create_rejects_splits_over_one(self, db_session):
        from app.exceptions import AppException

        with pytest.raises(AppException) as exc_info:
            await DatasetService().create(
                db_session,
                DatasetCreate(
                    name="bad", dataset_type="telemetry",
                    splits={"train": 1.0, "test": 0.5},
                ),
            )
        assert exc_info.value.status_code == 400

    @pytest.mark.asyncio
    async def test_version_increments_per_name(self, db_session):
        svc = DatasetService()
        first = await svc.create(db_session, DatasetCreate(name="ds", dataset_type="other"))
        second = await svc.create(db_session, DatasetCreate(name="ds", dataset_type="other"))
        assert second.version == "1.0.1"

    @pytest.mark.asyncio
    async def test_status_transition_and_add_examples(self, db_session):
        svc = DatasetService()
        dataset = await svc.create(db_session, DatasetCreate(name="ds", dataset_type="other", total_examples=10))
        await svc.set_status(db_session, dataset.id, "ready")
        assert dataset.status == "ready"
        await svc.add_examples(db_session, dataset.id, 25)
        assert dataset.total_examples == 35


# ── Training Pipeline ────────────────────────────────────────────────────


class TestTrainingService:
    @pytest.mark.asyncio
    async def test_submit_requires_ready_dataset(self, db_session):
        from app.exceptions import AppException

        svc = DatasetService()
        draft = await svc.create(db_session, DatasetCreate(name="draft_ds", dataset_type="other"))
        with pytest.raises(AppException) as exc_info:
            await TrainingService().submit(
                db_session,
                TrainingJobCreate(model_name="failure_pred", algorithm="hybrid", dataset_id=draft.id),
            )
        assert exc_info.value.status_code == 409

    @pytest.mark.asyncio
    async def test_submit_rejects_unknown_algorithm(self, db_session):
        from app.exceptions import AppException

        dataset = await _ready_dataset(db_session)
        with pytest.raises(AppException) as exc_info:
            await TrainingService().submit(
                db_session,
                TrainingJobCreate(model_name="failure_pred", algorithm="snakes", dataset_id=dataset.id),
            )
        assert exc_info.value.status_code == 400

    @pytest.mark.asyncio
    async def test_run_job_registers_experimental_model(self, db_session):
        dataset = await _ready_dataset(db_session)
        svc = TrainingService()
        job = await svc.submit(
            db_session,
            TrainingJobCreate(model_name="failure_pred", algorithm="hybrid", dataset_id=dataset.id),
        )
        assert job.status == "queued"
        await svc.run_job(db_session, job.id)
        assert job.status == "succeeded"
        assert job.model_version == "1.0.0"
        assert job.metrics and job.metrics.get("accuracy") is not None
        assert job.artifact_uri == "mlartifacts/failure_pred/1.0.0/metadata.json"
        model = (
            await db_session.execute(select(MLModel).where(MLModel.name == "failure_pred"))
        ).scalars().first()
        assert model is not None
        assert model.state == "experimental"
        assert model.training_job_id == job.id
        assert model.dataset_id == dataset.id
        assert model.parent_version == "1.0.0"

    @pytest.mark.asyncio
    async def test_run_job_fails_on_empty_dataset(self, db_session):
        from app.exceptions import AppException

        svc = DatasetService()
        dataset = await svc.create(
            db_session,
            DatasetCreate(name="empty_ds", dataset_type="other", total_examples=0,
                          splits={"train": 1.0}),
        )
        await svc.set_status(db_session, dataset.id, "ready")
        job = await TrainingService().submit(
            db_session,
            TrainingJobCreate(model_name="failure_pred", algorithm="lightgbm", dataset_id=dataset.id),
        )
        with pytest.raises(AppException) as exc_info:
            await TrainingService().run_job(db_session, job.id)
        assert exc_info.value.status_code == 409
        assert job.status == "failed"
        assert job.error_message

    @pytest.mark.asyncio
    async def test_cancel_running_job(self, db_session):
        dataset = await _ready_dataset(db_session)
        svc = TrainingService()
        job = await svc.submit(
            db_session,
            TrainingJobCreate(model_name="failure_pred", algorithm="hybrid", dataset_id=dataset.id),
        )
        job.status = "running"
        await db_session.flush()
        await svc.cancel(db_session, job.id)
        assert job.status == "cancelled"


# ── Deployments ──────────────────────────────────────────────────────────


async def _production_model(session, name="failure_pred", version="1.0.0"):
    svc = ModelRegistryService()
    model = await _register(
        session, name=name, family="prediction",
        version=version, task_type="failure_probability",
    )
    await svc.change_state(session, model.id, "staging")
    await svc.change_state(session, model.id, "production")
    return model


class TestDeploymentService:
    @pytest.mark.asyncio
    async def test_deploy_staging_model_promotes_to_production(self, db_session):
        svc = ModelRegistryService()
        model = await _register(db_session, name="failure_pred", family="prediction", task_type="failure_probability")
        await svc.change_state(db_session, model.id, "staging")
        deployment = await DeploymentService().deploy(
            db_session, DeploymentCreate(model_id=model.id)
        )
        assert deployment.strategy == "stable"
        assert deployment.traffic_percentage == 100
        assert model.state == "production"

    @pytest.mark.asyncio
    async def test_deploy_rejects_experimental_model(self, db_session):
        from app.exceptions import AppException

        model = await _register(db_session)
        with pytest.raises(AppException) as exc_info:
            await DeploymentService().deploy(db_session, DeploymentCreate(model_id=model.id))
        assert exc_info.value.status_code == 409

    @pytest.mark.asyncio
    async def test_resolve_single_production_model(self, db_session):
        await _production_model(db_session, version="1.0.0")
        result = await DeploymentService().resolve_model(db_session, family="prediction")
        assert result["version"] == "1.0.0"
        assert result["strategy"] == "stable"
        assert result["serving_version"] == "1.0.0"

    @pytest.mark.asyncio
    async def test_resolve_without_production_model(self, db_session):
        from app.exceptions import AppException

        await _register(db_session)
        with pytest.raises(AppException) as exc_info:
            await DeploymentService().resolve_model(db_session, family="prediction")
        assert exc_info.value.status_code == 404

    @pytest.mark.asyncio
    async def test_canary_routing_is_deterministic(self, db_session):
        first = await _production_model(db_session, version="1.0.0")
        await DeploymentService().deploy(db_session, DeploymentCreate(model_id=first.id))
        svc = ModelRegistryService()
        second = await _register(
            db_session, name="failure_pred", family="prediction",
            version="1.0.1", task_type="failure_probability",
        )
        await svc.change_state(db_session, second.id, "staging")
        await DeploymentService().deploy(
            db_session,
            DeploymentCreate(model_id=second.id, strategy="canary", traffic_percentage=10),
        )
        service = DeploymentService()
        r1 = await service.resolve_model(db_session, family="prediction", routing_key="tower-42")
        r2 = await service.resolve_model(db_session, family="prediction", routing_key="tower-42")
        assert r1["serving_version"] == r2["serving_version"]
        assert r1["strategy"] == "canary"
        assert r1["traffic_percentage"] == 10
        # hash split: some keys go canary, some stable
        versions = {r1["serving_version"]}
        for i in range(50):
            versions.add((await service.resolve_model(
                db_session, family="prediction", routing_key=f"tower-{i}"
            ))["serving_version"])
        assert len(versions) == 2

    @pytest.mark.asyncio
    async def test_deactivate_deployment(self, db_session):
        model = await _production_model(db_session)
        deployment = await DeploymentService().deploy(db_session, DeploymentCreate(model_id=model.id))
        await DeploymentService().deactivate(db_session, deployment.id)
        assert deployment.is_active is False
        assert deployment.deactivated_at is not None


# ── Monitoring / Drift ───────────────────────────────────────────────────


class TestMonitoringService:
    @pytest.mark.asyncio
    async def test_psi_zero_for_identical_distributions(self, db_session):
        data = [1.0, 1.2, 1.1, 0.9, 1.05, 1.3, 1.15, 0.95, 1.0, 1.1, 1.2, 1.0]
        assert MonitoringService.psi(data, data) == 0.0

    @pytest.mark.asyncio
    async def test_psi_positive_for_shifted_distributions(self, db_session):
        baseline = [1.0 + i * 0.1 for i in range(50)]
        current = [8.0 + i * 0.1 for i in range(50)]
        psi = MonitoringService.psi(baseline, current)
        assert psi > 0.5

    @pytest.mark.asyncio
    async def test_class_shift_measures_max_frequency_change(self, db_session):
        shift = MonitoringService.class_shift(
            {"normal": 0.8, "failure": 0.2}, {"normal": 0.5, "failure": 0.5}
        )
        assert shift == 0.3

    @pytest.mark.asyncio
    async def test_p95_calculation(self, db_session):
        assert MonitoringService.p95([10, 20, 30, 40, 50, 60, 70, 80, 90, 100]) == 100.0
        assert MonitoringService.p95([]) is None

    @pytest.mark.asyncio
    async def test_check_model_persists_drift_metrics(self, db_session):
        model = await _register(db_session, family="prediction", task_type="failure_probability")
        await _production_model(db_session, version="1.0.0")
        service = MonitoringService()
        service.record_inference(model.id, latency_ms=250.0, success=True)
        service.record_inference(model.id, latency_ms=280.0, success=False)
        report = await service.check_model(
            db_session,
            model,
            current_features={"pixel_intensity": [8.0, 8.1, 8.2, 7.9, 8.05]},
            current_class_freq={"normal": 0.4, "failure": 0.6},
            current_accuracy=0.55,
        )
        assert report["overall_status"] in ("warning", "critical")
        rows = (await db_session.execute(select(PredictionMetric))).scalars().all()
        types = {row.metric_type for row in rows}
        assert {"data_drift", "prediction_drift", "accuracy_drop", "latency", "inference_error"} <= types
        assert report["error_rate"] == 0.5

    @pytest.mark.asyncio
    async def test_healthy_model_returns_ok(self, db_session):
        model = await _register(
            db_session, family="prediction", task_type="failure_probability",
            metrics={"accuracy": 0.95},
        )
        report = await MonitoringService().check_model(
            db_session, model, current_accuracy=0.94,
            current_class_freq={"normal": 0.82, "attention": 0.12, "failure": 0.06},
        )
        assert report["overall_status"] == "ok"
        assert report["accuracy_drop"] == 0.01

    @pytest.mark.asyncio
    async def test_latest_status_returns_newest_per_type(self, db_session):
        model = await _register(db_session)
        service = MonitoringService()
        await service.check_model(db_session, model, current_accuracy=0.94)
        await service.check_model(db_session, model, current_accuracy=0.9)
        statuses = await service.latest_status(db_session, model.id)
        assert statuses["accuracy_drop"]["value"] == 0.01


# ── Evaluation & Comparison ──────────────────────────────────────────────


class TestEvaluationService:
    @pytest.mark.asyncio
    async def test_evaluate_quality_score(self, db_session):
        model = await _register(db_session, family="prediction", task_type="failure_probability",
                                metrics={"accuracy": 0.9, "f1": 0.8, "precision": 0.85, "recall": 0.75})
        summary = await EvaluationService().evaluate(db_session, model.id)
        assert summary["quality_score"] == 0.825
        assert summary["model_version"] == "1.0.0"

    @pytest.mark.asyncio
    async def test_compare_verdict_prefers_better_model(self, db_session):
        weak = await _register(db_session, name="weak", family="prediction", task_type="failure_probability",
                               metrics={"accuracy": 0.6, "f1": 0.5})
        strong = await _register(db_session, name="strong", family="prediction", task_type="failure_probability",
                                 metrics={"accuracy": 0.9, "f1": 0.8})
        result = await EvaluationService().compare(db_session, weak.id, strong.id)
        assert "strong" in result.verdict
        assert result.differences


# ── Explainability ───────────────────────────────────────────────────────


class TestExplainabilityService:
    @pytest.mark.asyncio
    async def test_explain_persists_confidence_importance_reasoning(self, db_session):
        model = await _register(
            db_session, family="prediction", task_type="failure_probability",
            feature_importance=[
                {"feature": "vibration_rms", "importance": 0.6},
                {"feature": "temperature", "importance": 0.3},
            ],
        )
        record = await ExplainabilityService().explain(
            db_session,
            model,
            prediction_input={"vibration_rms": 8.0, "temperature": 72.0},
            prediction_output={"confidence": 0.92, "prediction": "failure"},
            prediction_id="pred-1",
        )
        assert record.confidence == 0.92
        assert record.feature_importance["vibration_rms"] == 0.6
        assert "vibration_rms (0.60)" in record.reasoning
        assert "92.00%" in record.reasoning
        assert "failure" in record.reasoning
        assert record.prediction_id == "pred-1"

    @pytest.mark.asyncio
    async def test_explain_without_output_has_no_confidence(self, db_session):
        model = await _register(db_session)
        record = await ExplainabilityService().explain(db_session, model, None, None)
        assert record.confidence is None
        assert record.reasoning.endswith(".")


# ── ADK Agent Tools ──────────────────────────────────────────────────────


class TestAdkAgentTools:
    """Sync ADK tools run via asyncio.run over their own engine."""

    @pytest.fixture()
    def adk_env(self, monkeypatch):
        import asyncio

        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
        from sqlalchemy.pool import StaticPool

        from app.models.base import Base

        engine = create_async_engine(
            "sqlite+aiosqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        factory = async_sessionmaker(bind=engine, expire_on_commit=False)
        monkeypatch.setattr("app.database.async_session_factory", factory)

        async def _seed() -> None:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            async with factory() as session:
                svc = ModelRegistryService()
                model = await _register(
                    session, name="failure_pred", family="prediction",
                    task_type="failure_probability",
                    metrics={"accuracy": 0.9, "f1": 0.8, "precision": 0.85, "recall": 0.75},
                    feature_importance=[{"feature": "vibration_rms", "importance": 0.6}],
                )
                await svc.change_state(session, model.id, "staging")
                await svc.change_state(session, model.id, "production")
                other = await _register(
                    session, name="rul_pred", family="prediction",
                    task_type="rul", metrics={"accuracy": 0.7, "f1": 0.6},
                )
                await svc.change_state(session, other.id, "staging")
                await svc.change_state(session, other.id, "production")
                await session.commit()

        asyncio.run(_seed())
        yield
        asyncio.run(engine.dispose())

    def test_list_models_returns_entries(self, adk_env):
        models = list_models()
        assert len(models) == 2
        names = {m["name"] for m in models}
        assert names == {"failure_pred", "rul_pred"}
        assert all(m["state"] == "production" for m in models)

    def test_list_models_filters_by_state(self, adk_env):
        models = list_models(state="experimental")
        assert models == []

    def test_request_model_returns_production_version(self, adk_env):
        result = request_model(task_type="failure_probability", family="prediction")
        assert result["version"] == "1.0.0"
        assert result["model"] == "failure_pred"
        assert result["state"] == "production"

    def test_evaluate_predictions_returns_quality_summary(self, adk_env):
        models = list_models(family="prediction")
        model_id = next(m["id"] for m in models if m["name"] == "failure_pred")
        summary = evaluate_predictions(model_id)
        assert summary["quality_score"] == 0.825
        assert summary["model_version"] == "1.0.0"

    def test_compare_models_returns_verdict(self, adk_env):
        models = list_models(family="prediction")
        by_name = {m["name"]: m["id"] for m in models}
        result = compare_models(by_name["failure_pred"], by_name["rul_pred"])
        assert "failure_pred" in result["verdict"]
        assert result["differences"]

    def test_recommend_retraining_healthy_model(self, adk_env):
        models = list_models(family="prediction")
        model_id = next(m["id"] for m in models if m["name"] == "failure_pred")
        result = recommend_retraining(model_id)
        assert result["retraining_recommended"] is False
        assert "healthy" in result["reasoning"]

    def test_recommend_retraining_detects_drift(self, adk_env, monkeypatch):
        from app.mlops import monitoring as monitoring_module

        models = list_models(family="prediction")
        model_id = next(m["id"] for m in models if m["name"] == "failure_pred")

        async def _fake_latest_status(self, session, model_id):
            return {
                "data_drift": {"value": 0.6, "status": "critical", "threshold": 0.25},
                "accuracy_drop": {"value": 0.04, "status": "warning", "threshold": 0.05},
            }

        monkeypatch.setattr(monitoring_module.MonitoringService, "latest_status", _fake_latest_status)
        result = recommend_retraining(model_id)
        assert result["retraining_recommended"] is True
        assert "data drift" in result["reasoning"]
