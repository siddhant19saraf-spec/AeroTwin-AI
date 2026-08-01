"""Report ORM model — generated documents."""

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDMixin


class Report(Base, UUIDMixin):
    """A generated inspection or executive report."""

    tower_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("towers.id"), nullable=True, index=True
    )
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    gcs_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    preview_gcs_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    generated_by_agent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    report_metadata: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)
    date_from: Mapped[Date | None] = mapped_column(Date, nullable=True)
    date_to: Mapped[Date | None] = mapped_column(Date, nullable=True)
    generated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
