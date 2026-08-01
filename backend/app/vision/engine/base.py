"""Abstract base detector — defines the interface all detectors must implement.

Swap a detector by subclassing BaseDetector and registering it in the
detector registry. No pipeline code needs to change."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np

from app.vision.models.schemas import DetectionResult, ProcessingOptions


@dataclass
class DetectorMetadata:
    name: str
    version: str
    framework: str
    input_size: tuple[int, int]
    supported_defects: list[str]


class BaseDetector(ABC):
    """Abstract base class for all defect detectors.

    Subclasses must implement:
    - load_model()
    - detect()
    - metadata
    """

    def __init__(self) -> None:
        self._model: object | None = None
        self._loaded: bool = False

    @abstractmethod
    async def load_model(self) -> None:
        """Load the detection model into memory.

        Called once at startup or on first inference.
        """

    @abstractmethod
    async def detect(
        self,
        image: np.ndarray,
        options: ProcessingOptions | None = None,
    ) -> list[DetectionResult]:
        """Run detection on a single image.

        Args:
            image: RGB numpy array (H, W, 3).
            options: Optional processing overrides.

        Returns:
            List of DetectionResult objects.
        """

    @property
    @abstractmethod
    def metadata(self) -> DetectorMetadata:
        """Return detector metadata for identification."""

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    async def ensure_loaded(self) -> None:
        if not self._loaded:
            await self.load_model()

    async def unload(self) -> None:
        self._model = None
        self._loaded = False


DETECTOR_REGISTRY: dict[str, type[BaseDetector]] = {}


def register_detector(name: str) -> callable:
    """Decorator to register a detector class in the global registry."""
    def wrapper(cls: type[BaseDetector]) -> type[BaseDetector]:
        DETECTOR_REGISTRY[name] = cls
        return cls
    return wrapper


def get_detector(name: str = "yolo") -> BaseDetector:
    """Factory: instantiate a detector by registered name."""
    cls = DETECTOR_REGISTRY.get(name)
    if cls is None:
        msg = f"Unknown detector '{name}'. Registered: {list(DETECTOR_REGISTRY)}"
        raise ValueError(msg)
    return cls()
