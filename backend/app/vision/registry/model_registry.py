"""Model registry — manages detector versions, loading, GPU/CPU inference."""

from typing import Any

import structlog

from app.vision.models.schemas import ModelInfo

logger = structlog.get_logger(__name__)


class ModelRegistry:
    """Registry of available detection models with versioning."""

    def __init__(self):
        self._models: dict[str, dict[str, Any]] = {}
        self._versions: dict[str, list[str]] = {}
        self._active: dict[str, str] = {}
        self._gpu_available = self._check_gpu()

    def _check_gpu(self) -> bool:
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False

    def register(
        self,
        name: str,
        version: str,
        framework: str,
        input_size: tuple[int, int],
        supported_defects: list[str],
        load_fn=None,
    ):
        key = f"{name}:{version}"
        self._models[key] = {
            "name": name,
            "version": version,
            "framework": framework,
            "input_size": input_size,
            "supported_defects": supported_defects,
            "load_fn": load_fn,
            "is_loaded": False,
            "instance": None,
        }
        if name not in self._versions:
            self._versions[name] = []
        self._versions[name].append(version)
        if name not in self._active:
            self._active[name] = version
        logger.info("model_registered", name=name, version=version, framework=framework)

    def set_active(self, name: str, version: str) -> bool:
        if name not in self._versions or version not in self._versions[name]:
            return False
        self._active[name] = version
        logger.info("model_set_active", name=name, version=version)
        return True

    def get_active_version(self, name: str) -> str | None:
        return self._active.get(name)

    def get_versions(self, name: str) -> list[str]:
        return self._versions.get(name, [])

    def get_model_info(self, name: str, version: str | None = None) -> ModelInfo | None:
        ver = version or self._active.get(name)
        if not ver:
            return None
        key = f"{name}:{ver}"
        entry = self._models.get(key)
        if not entry:
            return None
        return ModelInfo(
            name=entry["name"],
            framework=entry["framework"],
            version=entry["version"],
            is_loaded=entry["is_loaded"],
            input_size=entry.get("input_size"),
            supported_defects=entry["supported_defects"],
            gpu_available=self._gpu_available,
        )

    def list_models(self) -> list[ModelInfo]:
        result = []
        for key, entry in self._models.items():
            result.append(ModelInfo(
                name=entry["name"],
                framework=entry["framework"],
                version=entry["version"],
                is_loaded=entry["is_loaded"],
                input_size=entry.get("input_size"),
                supported_defects=entry["supported_defects"],
                gpu_available=self._gpu_available,
            ))
        return result

    def load_model(self, name: str, version: str | None = None) -> bool:
        ver = version or self._active.get(name)
        if not ver:
            return False
        key = f"{name}:{ver}"
        entry = self._models.get(key)
        if not entry:
            return False
        if entry["is_loaded"]:
            return True
        if entry["load_fn"]:
            try:
                entry["instance"] = entry["load_fn"]()
                entry["is_loaded"] = True
                logger.info("model_loaded", name=name, version=ver)
                return True
            except Exception as e:
                logger.error("model_load_failed", name=name, version=ver, error=str(e))
                return False
        entry["is_loaded"] = True
        return True

    def get_device(self) -> str:
        if self._gpu_available:
            return "cuda"
        return "cpu"

    @property
    def supported_models(self) -> list[str]:
        return list(self._versions.keys())


_registry: ModelRegistry | None = None


def get_model_registry() -> ModelRegistry:
    global _registry
    if _registry is None:
        _registry = ModelRegistry()
    return _registry
