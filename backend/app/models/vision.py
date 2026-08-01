"""Vision inspection ORM models — AI detections, annotations, queue, timeline."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class VisionInspection(Base, UUIDMixin, TimestampMixin):
    """AI inspection run on an image by the Vision Engine."""
    image_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    image_width: Mapped[int] = mapped_column(Integer, default=0)
    image_height: Mapped[int] = mapped_column(Integer, default=0)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    format: Mapped[str] = mapped_column(String(10), default="jpg")
    mission_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("missions.id"), nullable=True, index=True)
    tower_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("towers.id"), nullable=True, index=True)
    drone_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    total_defects: Mapped[int] = mapped_column(Integer, default=0)
    overall_risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    average_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    processing_time_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    detector_used: Mapped[str] = mapped_column(String(100), default="yolo")
    model_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    inspected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class VisionDetection(Base, UUIDMixin, TimestampMixin):
    """Individual defect detection within a vision inspection."""
    vision_inspection_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("vision_inspections.id"), nullable=False, index=True)
    defect_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    component_category: Mapped[str] = mapped_column(String(50), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    repair_priority: Mapped[str] = mapped_column(String(20), default="monitor")
    requires_manual_review: Mapped[bool] = mapped_column(Boolean, default=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    bbox_x_min: Mapped[float] = mapped_column(Float, default=0.0)
    bbox_y_min: Mapped[float] = mapped_column(Float, default=0.0)
    bbox_x_max: Mapped[float] = mapped_column(Float, default=0.0)
    bbox_y_max: Mapped[float] = mapped_column(Float, default=0.0)
    segmentation_mask: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    image_width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    image_height: Mapped[int | None] = mapped_column(Integer, nullable=True)


class VisionAnnotatedImage(Base, UUIDMixin, TimestampMixin):
    """Annotated version of a vision inspection image with overlays."""
    vision_inspection_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("vision_inspections.id"), nullable=False, index=True)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    annotation_style: Mapped[str] = mapped_column(String(50), default="bounding_boxes")
    severity_filter: Mapped[str | None] = mapped_column(String(20), nullable=True)
    show_labels: Mapped[bool] = mapped_column(Boolean, default=True)
    show_confidence: Mapped[bool] = mapped_column(Boolean, default=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class VisionQueueItem(Base, UUIDMixin, TimestampMixin):
    """Background inference job queue for vision processing."""
    image_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    mission_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    tower_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    detector: Mapped[str] = mapped_column(String(100), default="yolo")
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    vision_inspection_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    processing_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)


class VisionTimelineEvent(Base, UUIDMixin, TimestampMixin):
    """Timeline events for vision inspection lifecycle tracking."""
    vision_inspection_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("vision_inspections.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
