"""Pydantic schemas for vision engine I/O — detection results, metadata, reports."""

from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from app.vision.models.enums import (
    ComponentCategory,
    DefectType,
    InspectionStatus,
    ProcessingStage,
    QueueStatus,
    RepairPriority,
    SeverityLevel,
)


class BoundingBox(BaseModel):
    x_min: float = Field(ge=0.0)
    y_min: float = Field(ge=0.0)
    x_max: float = Field(ge=0.0)
    y_max: float = Field(ge=0.0)
    width: float = Field(ge=0.0)
    height: float = Field(ge=0.0)

    @property
    def area(self) -> float:
        return self.width * self.height

    @property
    def center(self) -> tuple[float, float]:
        return ((self.x_min + self.x_max) / 2, (self.y_min + self.y_max) / 2)


class ImageMetadata(BaseModel):
    filename: str
    file_size_bytes: int = Field(ge=0)
    format: str
    width_px: int = Field(ge=1)
    height_px: int = Field(ge=1)
    color_channels: int = Field(default=3, ge=1)
    compression_ratio: float | None = None
    exif_data: dict | None = None
    gps_coordinates: dict | None = None
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    storage_path: str | None = None
    original_filename: str | None = None


class DetectionResult(BaseModel):
    detection_id: str = Field(default_factory=lambda: str(uuid4()))
    defect_type: DefectType
    component_category: ComponentCategory
    severity: SeverityLevel
    confidence_score: float = Field(ge=0.0, le=1.0)
    bbox: BoundingBox
    segmentation_mask: list[list[float]] | None = None
    image_path: str | None = None
    image_width: int | None = None
    image_height: int | None = None
    risk_score: float | None = Field(default=None, ge=0.0, le=1.0)
    repair_priority: RepairPriority = RepairPriority.monitor
    explanation: str | None = None
    recommendation: str | None = None
    affected_area_description: str | None = None
    recommended_inspection: str | None = None
    recommended_repair: str | None = None
    requires_manual_review: bool = False


class BatchDetectionResult(BaseModel):
    batch_id: str = Field(default_factory=lambda: str(uuid4()))
    images_processed: int = 0
    images_failed: int = 0
    total_defects_found: int = 0
    results: list[DetectionResult] = Field(default_factory=list)
    status: InspectionStatus = InspectionStatus.completed
    processing_time_ms: float | None = None
    errors: list[str] = Field(default_factory=list)


class ProcessingOptions(BaseModel):
    conf_threshold: float | None = None
    iou_threshold: float | None = None
    image_size: int | None = None
    enable_preprocessing: bool = True
    enable_explanation: bool = True
    enable_clahe: bool = True
    enable_denoising: bool = True
    enable_sharpening: bool = True
    generate_defect_summary: bool = True
    generate_annotated_image: bool = False
    max_detections_per_image: int = 300
    detector: str = "yolo"


class ExplanationEntry(BaseModel):
    detection_id: str
    defect_type: DefectType
    confidence_score: float
    reasoning: str
    confidence_explanation: str | None = None
    affected_area: str | None = None
    recommended_inspection: str | None = None
    recommended_repair: str | None = None
    visual_cues: list[str] = Field(default_factory=list)
    similar_patterns: list[str] = Field(default_factory=list)


class DefectSummary(BaseModel):
    total_defects: int = 0
    by_severity: dict[str, int] = Field(default_factory=lambda: {s.value: 0 for s in SeverityLevel})
    by_type: dict[str, int] = Field(default_factory=dict)
    by_component: dict[str, int] = Field(default_factory=dict)
    by_priority: dict[str, int] = Field(default_factory=dict)
    average_confidence: float = 0.0
    overall_risk_score: float = 0.0
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    normal_count: int = 0
    requires_manual_review: int = 0


class InspectionReport(BaseModel):
    report_id: str = Field(default_factory=lambda: str(uuid4()))
    inspection_id: UUID | None = None
    tower_id: UUID | None = None
    mission_id: UUID | None = None
    status: InspectionStatus = InspectionStatus.pending
    current_stage: ProcessingStage = ProcessingStage.upload
    image_metadata: ImageMetadata | None = None
    detections: list[DetectionResult] = Field(default_factory=list)
    summary: DefectSummary | None = None
    explanations: list[ExplanationEntry] = Field(default_factory=list)
    annotated_image_path: str | None = None
    processing_stages: dict[str, float] = Field(default_factory=dict)
    total_processing_time_ms: float | None = None
    detector_used: str = "yolo"
    model_version: str | None = None
    error_message: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None


class ImageUploadResponse(BaseModel):
    filename: str
    storage_path: str
    file_size_bytes: int
    width_px: int
    height_px: int
    format: str
    content_type: str
    upload_id: str = Field(default_factory=lambda: str(uuid4()))
    message: str = "Image uploaded successfully"


class InferenceQueueItem(BaseModel):
    queue_id: str = Field(default_factory=lambda: str(uuid4()))
    image_path: str
    original_filename: str
    mission_id: str | None = None
    tower_id: str | None = None
    detector: str = "yolo"
    status: QueueStatus = QueueStatus.queued
    retry_count: int = 0
    max_retries: int = 3
    error_message: str | None = None
    inspection_id: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class InferenceQueueResponse(BaseModel):
    items: list[InferenceQueueItem]
    total: int
    queued: int
    processing: int
    completed: int
    failed: int


class AnnotatedImageResponse(BaseModel):
    inspection_id: str
    annotated_image_path: str
    annotation_style: str
    severity_filter: str | None = None
    show_labels: bool = True
    show_confidence: bool = True
    generated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class ModelInfo(BaseModel):
    name: str
    framework: str
    version: str | None = None
    is_loaded: bool = False
    input_size: tuple[int, int] | None = None
    supported_defects: list[str] = Field(default_factory=list)
    gpu_available: bool = False


class InspectionTimelineEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    inspection_id: str
    event_type: str
    description: str
    details: dict | None = None
    occurred_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class InspectionTimeline(BaseModel):
    inspection_id: str
    events: list[InspectionTimelineEvent] = Field(default_factory=list)
    total: int = 0
