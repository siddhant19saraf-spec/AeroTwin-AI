"""Vision engine configuration — model paths, thresholds, and processing settings."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class VisionSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AEROTWIN_VISION_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    model_path: str = "yolov8n.pt"
    model_device: str = "cpu"
    model_conf_threshold: float = 0.25
    model_iou_threshold: float = 0.45
    model_image_size: int = 640
    model_max_detections: int = 300
    model_half_precision: bool = False

    preprocessing_enabled: bool = True
    preprocessing_clahe_enabled: bool = True
    preprocessing_denoise_enabled: bool = True
    preprocessing_sharpen_enabled: bool = True
    preprocessing_auto_rotate: bool = True

    confidence_threshold_reportable: float = 0.60
    confidence_threshold_low: float = 0.30
    confidence_threshold_critical: float = 0.85

    upload_max_size_mb: int = 50
    upload_allowed_formats: str = "jpg,jpeg,png,tiff,bmp,webp"
    upload_storage_path: str = "uploads/inspections"

    batch_max_images: int = 50
    batch_max_parallel: int = 4

    explanation_enabled: bool = True
    explanation_max_defects: int = 10

    risk_score_weights: str = '{"severity": 0.5, "confidence": 0.3, "component_criticality": 0.2}'

    enable_fallback_detection: bool = True
    fallback_confidence: float = 0.15

    @property
    def allowed_formats_list(self) -> list[str]:
        return [f.strip().lower() for f in self.upload_allowed_formats.split(",")]

    @property
    def upload_max_size_bytes(self) -> int:
        return self.upload_max_size_mb * 1024 * 1024

    @property
    def storage_path(self) -> Path:
        return Path(self.upload_storage_path)

    @property
    def risk_weights(self) -> dict[str, float]:
        import json
        return json.loads(self.risk_score_weights)


_settings: VisionSettings | None = None


def get_vision_settings() -> VisionSettings:
    global _settings
    if _settings is None:
        _settings = VisionSettings()
    return _settings
