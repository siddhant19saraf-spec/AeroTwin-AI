"""Tests for the model registry."""

import pytest

from app.vision.registry.model_registry import ModelRegistry, get_model_registry


@pytest.fixture
def registry():
    reg = ModelRegistry()
    reg.register(
        name="yolo",
        version="1.0.0",
        framework="ultralytics",
        input_size=(640, 640),
        supported_defects=["rust", "corrosion", "crack"],
    )
    reg.register(
        name="yolo",
        version="2.0.0",
        framework="ultralytics",
        input_size=(1280, 1280),
        supported_defects=["rust", "corrosion", "crack", "broken_bolt"],
    )
    reg.register(
        name="rt-detr",
        version="1.0.0",
        framework="huggingface",
        input_size=(800, 800),
        supported_defects=["rust", "corrosion"],
    )
    return reg


def test_register_models(registry):
    models = registry.list_models()
    assert len(models) >= 3


def test_get_versions(registry):
    versions = registry.get_versions("yolo")
    assert "1.0.0" in versions
    assert "2.0.0" in versions


def test_get_active_version_default(registry):
    version = registry.get_active_version("yolo")
    assert version == "1.0.0"


def test_set_active_version(registry):
    success = registry.set_active("yolo", "2.0.0")
    assert success is True
    assert registry.get_active_version("yolo") == "2.0.0"


def test_set_nonexistent_version(registry):
    success = registry.set_active("yolo", "3.0.0")
    assert success is False


def test_get_model_info(registry):
    info = registry.get_model_info("yolo", "1.0.0")
    assert info is not None
    assert info.name == "yolo"
    assert info.framework == "ultralytics"
    assert info.input_size == (640, 640)


def test_get_model_info_active_version(registry):
    info = registry.get_model_info("yolo")
    assert info is not None
    assert info.version == "1.0.0"


def test_get_nonexistent_model(registry):
    info = registry.get_model_info("nonexistent")
    assert info is None


def test_load_model(registry):
    success = registry.load_model("yolo", "1.0.0")
    assert success is True
    info = registry.get_model_info("yolo", "1.0.0")
    assert info.is_loaded is True


def test_load_model_with_load_fn(registry):
    called = False
    def fake_load():
        nonlocal called
        called = True
        return "model_instance"
    registry.register(
        name="custom",
        version="1.0.0",
        framework="torch",
        input_size=(640, 640),
        supported_defects=["rust"],
        load_fn=fake_load,
    )
    success = registry.load_model("custom", "1.0.0")
    assert success is True
    assert called is True


def test_supported_models(registry):
    models = registry.supported_models
    assert "yolo" in models
    assert "rt-detr" in models


def test_get_device(registry):
    device = registry.get_device()
    assert device in ("cpu", "cuda")


def test_get_model_registry_singleton():
    r1 = get_model_registry()
    r2 = get_model_registry()
    assert r1 is r2
