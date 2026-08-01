"""Executive intelligence schemas — dashboard, analytics, insights, reports."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class KpiValue(BaseModel):
    """A single KPI with trend metadata."""

    key: str
    label: str
    value: float
    display: str
    unit: str | None = None
    trend: float | None = None
    trend_label: str | None = None
    is_up_good: bool = True
    status: str = "neutral"  # good | warning | critical | neutral


class TrendPoint(BaseModel):
    """A single point in a time series."""

    label: str
    value: float | None = None
    secondary_value: float | None = None


class Series(BaseModel):
    """A named time series for charts."""

    key: str
    label: str
    points: list[TrendPoint] = Field(default_factory=list)


class RiskMatrixCell(BaseModel):
    """Cell in the probability x impact risk matrix."""

    probability: str
    impact: str
    count: int = 0
    items: list[dict] = Field(default_factory=list)


class RiskMatrix(BaseModel):
    """Risk matrix with severity distribution."""

    probabilities: list[str] = Field(default_factory=list)
    impacts: list[str] = Field(default_factory=list)
    cells: list[RiskMatrixCell] = Field(default_factory=list)
    summary: dict = Field(default_factory=dict)


class AssetRankingRow(BaseModel):
    """A ranked asset with health, risk, and maintenance context."""

    rank: int
    tower_id: UUID
    name: str
    region: str | None = None
    health_score: float | None = None
    risk_score: float | None = None
    risk_level: str = "unknown"
    defect_count: int = 0
    critical_defects: int = 0
    open_defects: int = 0
    overdue_maintenance: int = 0
    avg_rul_days: float | None = None
    status: str = "active"


class DashboardSummary(BaseModel):
    """The full executive dashboard snapshot."""

    generated_at: datetime = Field(default_factory=datetime.utcnow)
    fleet: dict = Field(default_factory=dict)
    kpis: list[KpiValue] = Field(default_factory=list)
    series: dict[str, list[Series]] = Field(default_factory=dict)
    risk_matrix: RiskMatrix | None = None
    asset_ranking: list[AssetRankingRow] = Field(default_factory=list)
    top_risks: list[dict] = Field(default_factory=list)
    insights: list[dict] = Field(default_factory=list)
    source: str = "live"


class AnalyticsReport(BaseModel):
    """Aggregated analytics for a period and dimension."""

    period: str = "daily"
    dimension: str = "missions"
    date_from: date | None = None
    date_to: date | None = None
    total: int = 0
    series: list[TrendPoint] = Field(default_factory=list)
    breakdown: dict = Field(default_factory=dict)
    summary: dict = Field(default_factory=dict)


class InsightItem(BaseModel):
    """A single executive insight."""

    id: str
    type: str = "info"  # positive | negative | warning | info | action
    title: str
    message: str
    metric: str | None = None
    value: str | None = None
    severity: str = "info"


class CopilotResponse(BaseModel):
    """Response from the AI Executive Copilot."""

    question: str | None = None
    summary: str
    key_findings: list[str] = Field(default_factory=list)
    business_risks: list[str] = Field(default_factory=list)
    maintenance_priorities: list[str] = Field(default_factory=list)
    cost_optimizations: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    agent: str = "executive_copilot"


class ReportGenerateRequest(BaseModel):
    """Request to generate a report (synchronous or background)."""

    report_type: str = Field(..., description="inspection|mission|maintenance|executive|compliance|fleet")
    title: str | None = None
    tower_id: UUID | None = None
    tower_ids: list[UUID] = Field(default_factory=list)
    date_from: date | None = None
    date_to: date | None = None
    format: str = "pdf"  # pdf | xlsx | csv | json
    background: bool = True
    metadata: dict | None = None


class ExportRequest(BaseModel):
    """Request to start an async export job."""

    report_type: str = "executive"
    format: str = "xlsx"  # pdf | xlsx | csv | json
    tower_ids: list[UUID] = Field(default_factory=list)
    tower_id: UUID | None = None
    date_from: date | None = None
    date_to: date | None = None


class ExportJob(BaseModel):
    """Status of an export job."""

    id: UUID
    report_type: str
    format: str
    status: str = "pending"  # pending | running | completed | failed
    file_path: str | None = None
    file_size_bytes: int | None = None
    error: str | None = None
    created_at: datetime
    completed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ScheduledReportCreate(BaseModel):
    """Create a scheduled report definition."""

    name: str = Field(..., max_length=200)
    report_type: str = "executive"
    cadence: str = "weekly"  # daily | weekly | monthly | quarterly | yearly
    format: str = "pdf"
    tower_ids: list[UUID] = Field(default_factory=list)
    recipients: list[str] = Field(default_factory=list)
    enabled: bool = True


class ScheduledReportResponse(BaseModel):
    """Scheduled report definition with next-run timing."""

    id: UUID
    name: str
    report_type: str
    cadence: str
    format: str
    tower_ids: list[UUID] | None = None
    recipients: list[str] | None = None
    enabled: bool = True
    last_run_at: datetime | None = None
    next_run_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReportResponse(BaseModel):
    """A generated report record."""

    id: UUID
    tower_id: UUID | None = None
    type: str
    title: str
    gcs_path: str
    file_size_bytes: int | None = None
    page_count: int | None = None
    generated_by_agent: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    generated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReportListResponse(BaseModel):
    items: list[ReportResponse]
    total: int
    page: int
    size: int
    pages: int
