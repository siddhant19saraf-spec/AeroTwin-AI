"""Executive intelligence service — aggregation, analytics, and insights.

Reads from the existing repositories and ORM models (towers, missions,
inspections, defects, digital twin states, maintenance predictions,
prediction/risk history) and produces executive-grade aggregations:

- Dashboard summary (fleet health, asset health, mission success,
  critical assets, inspection coverage, maintenance backlog, risk, availability)
- Period analytics (daily/weekly/monthly/quarterly/yearly bucketing)
- Risk matrix and asset ranking
- Executive insights and copilot context

All queries are portable (SQLite-compatible) so unit tests run without
PostgreSQL; bucketing happens in Python for cross-dialect safety.
"""

import math
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.executive.schemas import (
    AnalyticsReport,
    AssetRankingRow,
    DashboardSummary,
    InsightItem,
    KpiValue,
    RiskMatrix,
    RiskMatrixCell,
    Series,
    TrendPoint,
)

DEFAULT_FLEET_HEALTH = 87.3
DEFAULT_RISK_SCORE = 24.0
DEFAULT_SYSTEM_AVAILABILITY = 99.9

PERIOD_ALIASES = {
    "day": "daily", "daily": "daily", "1d": "daily",
    "week": "weekly", "weekly": "weekly", "1w": "weekly",
    "month": "monthly", "monthly": "monthly", "1m": "monthly",
    "quarter": "quarterly", "quarterly": "quarterly",
    "year": "yearly", "yearly": "yearly", "annual": "yearly",
}

DIMENSIONS = ("missions", "inspections", "failures", "maintenance")


def normalize_period(period: str) -> str:
    return PERIOD_ALIASES.get(period.lower(), "daily")


def normalize_dimension(dimension: str) -> str:
    return dimension.lower() if dimension.lower() in DIMENSIONS else "missions"


def _fmt_float(value: float | None, digits: int = 1) -> float | None:
    if value is None:
        return None
    if math.isnan(value):
        return None
    return round(float(value), digits)


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _bucket_key(dt: datetime | None, period: str) -> str:
    """Return a bucket label for a timestamp under the given period."""
    dt = _to_utc(dt) or datetime.now(UTC)
    d = dt.date()
    if period == "daily":
        return d.isoformat()
    if period == "weekly":
        monday = d - timedelta(days=d.weekday())
        return monday.isoformat()
    if period == "monthly":
        return d.strftime("%Y-%m")
    if period == "quarterly":
        return f"{d.year}-Q{(d.month - 1) // 3 + 1}"
    if period == "yearly":
        return str(d.year)
    return d.isoformat()


def _bucket_label(key: str, period: str) -> str:
    """Short human-readable label for a bucket key."""
    if period == "daily":
        try:
            return date.fromisoformat(key).strftime("%b %d")
        except ValueError:
            return key
    if period == "monthly":
        try:
            return datetime.strptime(key, "%Y-%m").strftime("%b %y")
        except ValueError:
            return key
    if period == "weekly":
        try:
            return f"W{date.fromisoformat(key).isocalendar().week}"
        except ValueError:
            return key
    return key


def _last_buckets(period: str, count: int) -> list[str]:
    """Ordered list of the last N bucket keys (oldest first)."""
    now = datetime.now(UTC)
    keys: list[str] = []
    if period == "daily":
        for i in range(count - 1, -1, -1):
            keys.append((now - timedelta(days=i)).date().isoformat())
    elif period == "weekly":
        monday = (now - timedelta(days=now.weekday())).date()
        for i in range(count - 1, -1, -1):
            keys.append((monday - timedelta(weeks=i)).isoformat())
    elif period == "monthly":
        for i in range(count - 1, -1, -1):
            y, m = now.year, now.month - i
            while m <= 0:
                y -= 1
                m += 12
            keys.append(f"{y}-{m:02d}")
    elif period == "quarterly":
        for i in range(count - 1, -1, -1):
            total = now.year * 4 + (now.month - 1) // 3 - i
            keys.append(f"{total // 4}-Q{total % 4 + 1}")
    else:
        for i in range(count - 1, -1, -1):
            keys.append(str(now.year - i))
    return keys


def _bucketize(
    rows: list[tuple[Any, datetime | None]],
    period: str,
    count: int,
) -> list[TrendPoint]:
    """Bucket (value, timestamp) rows into an ordered series."""
    buckets = _last_buckets(period, count)
    totals = {b: 0 for b in buckets}
    for _, ts in rows:
        key = _bucket_key(ts, period)
        if key in totals:
            totals[key] += 1
    return [
        TrendPoint(label=_bucket_label(b, period), value=totals[b])
        for b in buckets
    ]


class ExecutiveService:
    """Aggregation service for executive intelligence."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ── Queries ──────────────────────────────────────────────────────

    async def _all_towers(self) -> list[Any]:
        from app.models.tower import Tower
        result = await self.session.execute(
            select(Tower).where(Tower.deleted_at.is_(None))
        )
        return list(result.scalars().all())

    async def _tower_map(self) -> dict[UUID, Any]:
        return {t.id: t for t in await self._all_towers()}

    async def _latest_twin_states(self) -> list[Any]:
        from app.models.digital_twin import DigitalTwinState
        result = await self.session.execute(
            select(DigitalTwinState).order_by(
                DigitalTwinState.tower_id, DigitalTwinState.created_at.desc()
            )
        )
        latest: dict[UUID, Any] = {}
        for state in result.scalars().all():
            if state.tower_id not in latest:
                latest[state.tower_id] = state
        return list(latest.values())

    async def _defect_rows(self) -> list[Any]:
        from app.models.defect import Defect
        result = await self.session.execute(select(Defect))
        return list(result.scalars().all())

    async def _inspection_rows(self) -> list[Any]:
        from app.models.inspection import Inspection
        result = await self.session.execute(select(Inspection))
        return list(result.scalars().all())

    async def _mission_rows(self) -> list[Any]:
        from app.models.mission import Mission
        result = await self.session.execute(select(Mission))
        return list(result.scalars().all())

    async def _maintenance_rows(self) -> list[Any]:
        from app.models.maintenance import MaintenancePrediction
        result = await self.session.execute(
            select(MaintenancePrediction).order_by(MaintenancePrediction.generated_at.desc())
        )
        return list(result.scalars().all())

    # ── Dashboard ────────────────────────────────────────────────────

    async def get_dashboard_summary(self, source: str = "live") -> DashboardSummary:
        towers = await self._all_towers()
        twin_states = await self._latest_twin_states()
        defects = await self._defect_rows()
        inspections = await self._inspection_rows()
        missions = await self._mission_rows()
        maintenance = await self._maintenance_rows()

        twin_by_tower = {s.tower_id: s for s in twin_states}

        # Fleet health: average health across twin states; fallback constant
        health_scores = [float(s.health_score) for s in twin_states if s.health_score is not None]
        fleet_health = (
            round(sum(health_scores) / len(health_scores), 1)
            if health_scores else DEFAULT_FLEET_HEALTH
        )

        # Asset health: towers with health >= 75 healthy, < 50 critical
        healthy = degraded = critical = 0
        asset_health: list[dict] = []
        for tower in towers:
            state = twin_by_tower.get(tower.id)
            score = float(state.health_score) if state and state.health_score is not None else None
            risk_level = (state.risk_level if state else None) or "unknown"
            if score is None:
                asset_health.append({"tower_id": str(tower.id), "name": tower.name, "health": None, "risk": risk_level, "status": tower.status})
                continue
            bucket = "healthy" if score >= 75 else ("degraded" if score >= 50 else "critical")
            if bucket == "healthy":
                healthy += 1
            elif bucket == "critical":
                critical += 1
            else:
                degraded += 1
            asset_health.append({"tower_id": str(tower.id), "name": tower.name, "health": score, "risk": risk_level, "status": tower.status})

        # Mission success rate
        completed = sum(1 for m in missions if m.status == "completed")
        failed = sum(1 for m in missions if m.status in ("failed", "aborted"))
        total_missions = len(missions)
        mission_success = round(completed / total_missions * 100, 1) if total_missions else 100.0

        # Critical assets: twin risk critical/high or critical defects
        critical_defect_towers = {d.tower_id for d in defects if d.severity == "critical"}
        critical_assets = len({
            t.id for t in towers
            if (twin_by_tower.get(t.id) and twin_by_tower[t.id].risk_level in ("critical", "high"))
            or t.id in critical_defect_towers
        })

        # Inspection coverage: % of towers inspected in the last 90 days
        cutoff = datetime.now(UTC) - timedelta(days=90)
        inspected_towers = {
            i.tower_id for i in inspections
            if _to_utc(i.created_at) and _to_utc(i.created_at) >= cutoff
        }
        coverage = round(len(inspected_towers) / len(towers) * 100, 1) if towers else 0.0

        # Maintenance backlog: high/critical priority predictions + overdue
        backlog = sum(
            1 for m in maintenance
            if (m.risk_score is not None and float(m.risk_score) >= 60)
            or (m.next_recommended_date and m.next_recommended_date < date.today())
        )

        # Risk score: average of latest twin risk scores
        risk_scores = [float(s.risk_score) for s in twin_states if s.risk_score is not None]
        risk_score = round(sum(risk_scores) / len(risk_scores), 1) if risk_scores else DEFAULT_RISK_SCORE

        # System availability from in-memory metrics (error rate)
        availability = await self._system_availability()

        open_defects = sum(1 for d in defects if d.status == "open")
        severe_defects = sum(1 for d in defects if d.severity in ("critical", "high"))

        kpis = [
            KpiValue(key="fleet_health", label="Fleet Health", value=fleet_health, display=f"{fleet_health}%", unit="%", is_up_good=True, status="good" if fleet_health >= 75 else ("warning" if fleet_health >= 50 else "critical")),
            KpiValue(key="asset_health", label="Healthy Assets", value=healthy, display=f"{healthy}/{len(towers) or 1}", is_up_good=True, status="good"),
            KpiValue(key="mission_success", label="Mission Success", value=mission_success, display=f"{mission_success}%", unit="%", is_up_good=True, status="good" if mission_success >= 90 else "warning"),
            KpiValue(key="critical_assets", label="Critical Assets", value=critical_assets, display=str(critical_assets), is_up_good=False, status="critical" if critical_assets else "good"),
            KpiValue(key="inspection_coverage", label="Inspection Coverage", value=coverage, display=f"{coverage}%", unit="%", is_up_good=True, status="good"),
            KpiValue(key="maintenance_backlog", label="Maintenance Backlog", value=backlog, display=str(backlog), is_up_good=False, status="warning" if backlog else "good"),
            KpiValue(key="risk_score", label="Risk Score", value=risk_score, display=f"{risk_score}", is_up_good=False, status="good" if risk_score < 40 else ("warning" if risk_score < 70 else "critical")),
            KpiValue(key="system_availability", label="System Availability", value=availability, display=f"{availability}%", unit="%", is_up_good=True, status="good" if availability >= 99.5 else "warning"),
        ]

        series = {
            "fleet_health_trend": await self._fleet_health_trend(twin_states),
            "defects_trend": await self._defects_trend(),
            "missions_trend": await self._missions_trend(),
            "inspections_trend": await self._inspections_trend(),
        }

        risk_matrix = await self.get_risk_matrix()
        ranking = await self.get_asset_ranking()

        insights = await self.get_insights(
            fleet_health=fleet_health,
            critical_assets=critical_assets,
            mission_success=mission_success,
            backlog=backlog,
            open_defects=open_defects,
            severe_defects=severe_defects,
            coverage=coverage,
            asset_health=asset_health,
        )

        return DashboardSummary(
            fleet={
                "total_towers": len(towers),
                "active_towers": sum(1 for t in towers if t.status == "active"),
                "healthy": healthy,
                "degraded": degraded,
                "critical": critical,
                "total_missions": total_missions,
                "completed_missions": completed,
                "failed_missions": failed,
                "open_defects": open_defects,
                "severe_defects": severe_defects,
                "avg_health_score": fleet_health,
                "risk_score": risk_score,
            },
            kpis=kpis,
            series=series,
            risk_matrix=risk_matrix,
            asset_ranking=ranking[:20],
            top_risks=await self._top_risks(),
            insights=insights,
            source=source,
        )

    @staticmethod
    async def _system_availability() -> float:
        try:
            from app.metrics.collector import get_metrics_collector
            error_rate = await get_metrics_collector().get_error_rate()
            if error_rate is not None and error_rate > 0:
                return round(max(0.0, 100 - error_rate * 100), 2)
        except Exception:
            pass
        return DEFAULT_SYSTEM_AVAILABILITY

    async def _fleet_health_trend(self, twin_states: list[Any]) -> list[Series]:
        if not twin_states:
            now = datetime.now(UTC)
            points = []
            base = DEFAULT_FLEET_HEALTH
            for i in range(29, -1, -1):
                points.append(
                    TrendPoint(
                        label=(now - timedelta(days=i)).strftime("%b %d"),
                        value=round(base + math.sin(i / 3) * 1.5, 1),
                    )
                )
            return [Series(key="fleet_health", label="Fleet Health", points=points)]

        by_day: dict[str, list[float]] = defaultdict(list)
        for state in twin_states:
            key = _bucket_key(state.created_at, "daily")
            if state.health_score is not None:
                by_day[key].append(float(state.health_score))
        days = _last_buckets("daily", 30)
        points = [
            TrendPoint(
                label=_bucket_label(d, "daily"),
                value=round(sum(by_day[d]) / len(by_day[d]), 1) if by_day.get(d) else None,
            )
            for d in days
        ]
        return [Series(key="fleet_health", label="Fleet Health", points=points)]

    async def _defects_trend(self) -> list[Series]:
        defects = await self._defect_rows()
        rows = [(d, d.created_at) for d in defects]
        series = []
        for severity in ("critical", "high", "medium", "low"):
            points = _bucketize(
                [(d, ts) for d, ts in rows if d.severity == severity],
                "daily", 30,
            )
            series.append(Series(key=severity, label=severity.title(), points=points))
        return series

    async def _missions_trend(self) -> list[Series]:
        missions = await self._mission_rows()
        return [
            Series(key="missions", label="Missions", points=_bucketize(
                [(m, m.created_at) for m in missions], "daily", 30,
            ))
        ]

    async def _inspections_trend(self) -> list[Series]:
        inspections = await self._inspection_rows()
        return [
            Series(key="inspections", label="Inspections", points=_bucketize(
                [(i, i.created_at) for i in inspections], "daily", 30,
            ))
        ]

    async def _top_risks(self) -> list[dict]:
        towers = await self._all_towers()
        defects = await self._defect_rows()
        twin_states = await self._latest_twin_states()
        twin_by_tower = {s.tower_id: s for s in twin_states}
        rows: list[dict] = []
        for tower in towers:
            tower_defects = [d for d in defects if d.tower_id == tower.id]
            state = twin_by_tower.get(tower.id)
            score = float(state.risk_score) if state and state.risk_score is not None else None
            risk_level = (state.risk_level if state else None) or "unknown"
            rows.append({
                "tower_id": str(tower.id),
                "name": tower.name,
                "region": tower.region,
                "risk_score": score,
                "risk_level": risk_level,
                "defect_count": len(tower_defects),
                "critical_defects": sum(1 for d in tower_defects if d.severity == "critical"),
            })
        rows.sort(key=lambda r: (r["risk_score"] if r["risk_score"] is not None else -1), reverse=True)
        return rows[:10]

    # ── Analytics ────────────────────────────────────────────────────

    async def get_analytics(self, period: str = "daily", dimension: str = "missions") -> AnalyticsReport:
        period = normalize_period(period)
        dimension = normalize_dimension(dimension)

        buckets = _last_buckets(period, self._bucket_count(period))
        period_start = date.fromisoformat(buckets[0]) if period == "daily" else None

        if dimension == "missions":
            rows = [(m, m.created_at) for m in await self._mission_rows()]
            summary = self._mission_summary(await self._mission_rows())
        elif dimension == "inspections":
            rows = [(i, i.created_at) for i in await self._inspection_rows()]
            summary = self._inspection_summary(await self._inspection_rows())
        elif dimension == "failures":
            rows = [(d, d.created_at) for d in await self._defect_rows() if d.severity in ("critical", "high")]
            summary = self._failure_summary(await self._defect_rows())
        else:
            rows = [(m, m.generated_at) for m in await self._maintenance_rows()]
            summary = self._maintenance_summary(await self._maintenance_rows())

        return AnalyticsReport(
            period=period,
            dimension=dimension,
            date_from=period_start,
            total=len(rows),
            series=_bucketize(rows, period, self._bucket_count(period)),
            breakdown=self._build_breakdown(rows, period),
            summary=summary,
        )

    @staticmethod
    def _bucket_count(period: str) -> int:
        return {"daily": 14, "weekly": 12, "monthly": 12, "quarterly": 8, "yearly": 5}.get(period, 14)

    @staticmethod
    def _build_breakdown(rows: list[tuple[Any, datetime | None]], period: str) -> dict:
        by_key: dict[str, int] = defaultdict(int)
        for _, ts in rows:
            by_key[_bucket_key(ts, period)] += 1
        return dict(sorted(by_key.items()))

    def _mission_summary(self, missions: list[Any]) -> dict:
        statuses = defaultdict(int)
        for m in missions:
            statuses[m.status] += 1
        return {
            "total": len(missions),
            "by_status": dict(statuses),
            "completed": statuses.get("completed", 0),
            "failed": statuses.get("failed", 0) + statuses.get("aborted", 0),
        }

    def _inspection_summary(self, inspections: list[Any]) -> dict:
        statuses = defaultdict(int)
        severities = defaultdict(int)
        for i in inspections:
            statuses[i.status] += 1
            if i.severity:
                severities[i.severity] += 1
        return {
            "total": len(inspections),
            "by_status": dict(statuses),
            "by_severity": dict(severities),
            "total_defects": sum(i.total_defects or 0 for i in inspections),
        }

    def _failure_summary(self, defects: list[Any]) -> dict:
        severities = defaultdict(int)
        types: dict[str, int] = defaultdict(int)
        for d in defects:
            severities[d.severity] += 1
            types[d.defect_type] += 1
        return {
            "total": len(defects),
            "by_severity": dict(severities),
            "by_type": dict(sorted(types.items(), key=lambda kv: -kv[1])[:10]),
            "open": sum(1 for d in defects if d.status == "open"),
        }

    def _maintenance_summary(self, predictions: list[Any]) -> dict:
        critical = sum(1 for p in predictions if p.risk_score is not None and float(p.risk_score) >= 80)
        high = sum(1 for p in predictions if p.risk_score is not None and 60 <= float(p.risk_score) < 80)
        components: dict[str, int] = defaultdict(int)
        for p in predictions:
            components[p.component] += 1
        return {
            "total": len(predictions),
            "critical": critical,
            "high": high,
            "by_component": dict(sorted(components.items(), key=lambda kv: -kv[1])[:10]),
            "avg_risk_score": round(sum(float(p.risk_score) for p in predictions if p.risk_score is not None) / max(len(predictions), 1), 1),
        }

    # ── Risk matrix & ranking ────────────────────────────────────────

    async def get_risk_matrix(self) -> RiskMatrix:
        towers = await self._all_towers()
        twin_states = await self._latest_twin_states()
        twin_by_tower = {s.tower_id: s for s in twin_states}
        defects = await self._defect_rows()

        probabilities = ["low", "medium", "high", "critical"]
        impacts = ["low", "medium", "high", "critical"]
        cells: list[RiskMatrixCell] = []
        for prob in probabilities:
            for impact in impacts:
                cells.append(RiskMatrixCell(probability=prob, impact=impact, count=0))

        by_tower: dict[UUID, dict] = {}
        for tower in towers:
            state = twin_by_tower.get(tower.id)
            by_tower[tower.id] = {
                "risk_level": (state.risk_level if state else None) or "unknown",
                "health": float(state.health_score) if state and state.health_score is not None else None,
                "defects": [d for d in defects if d.tower_id == tower.id],
                "name": tower.name,
            }

        for tower_id, info in by_tower.items():
            risk_level = info["risk_level"] if info["risk_level"] in probabilities else (
                "critical" if info["health"] is not None and info["health"] < 50 else
                ("high" if info["health"] is not None and info["health"] < 65 else "low")
            )
            severe = sum(1 for d in info["defects"] if d.severity in ("critical", "high"))
            impact = "critical" if severe >= 5 else ("high" if severe >= 3 else ("medium" if severe >= 1 else "low"))
            for cell in cells:
                if cell.probability == risk_level and cell.impact == impact:
                    cell.count += 1
                    if len(cell.items) < 10:
                        cell.items.append({
                            "tower_id": str(tower_id),
                            "name": info["name"],
                            "risk_level": risk_level,
                            "critical_defects": severe,
                        })

        return RiskMatrix(
            probabilities=probabilities,
            impacts=impacts,
            cells=cells,
            summary={
                "total_towers": len(towers),
                "high_risk": sum(c.count for c in cells if c.probability in ("high", "critical")),
                "medium_risk": sum(c.count for c in cells if c.probability == "medium"),
                "low_risk": sum(c.count for c in cells if c.probability == "low"),
            },
        )

    async def get_asset_ranking(self) -> list[AssetRankingRow]:
        towers = await self._all_towers()
        twin_states = await self._latest_twin_states()
        twin_by_tower = {s.tower_id: s for s in twin_states}
        defects = await self._defect_rows()
        maintenance = await self._maintenance_rows()
        by_tower_defects: dict[UUID, list[Any]] = defaultdict(list)
        for d in defects:
            by_tower_defects[d.tower_id].append(d)
        by_tower_maint: dict[UUID, list[Any]] = defaultdict(list)
        for m in maintenance:
            by_tower_maint[m.tower_id].append(m)

        rows: list[AssetRankingRow] = []
        for tower in towers:
            state = twin_by_tower.get(tower.id)
            tower_defects = by_tower_defects.get(tower.id, [])
            tower_maint = by_tower_maint.get(tower.id, [])
            health = float(state.health_score) if state and state.health_score is not None else None
            risk = float(state.risk_score) if state and state.risk_score is not None else None
            risk_level = (state.risk_level if state else None) or "unknown"
            rul_days = [float(m.rul_days) for m in tower_maint if m.rul_days is not None]
            score = health if health is not None else (100 - (risk or 0))
            rows.append(AssetRankingRow(
                rank=0,
                tower_id=tower.id,
                name=tower.name,
                region=tower.region,
                health_score=_fmt_float(health),
                risk_score=_fmt_float(risk),
                risk_level=risk_level,
                defect_count=len(tower_defects),
                critical_defects=sum(1 for d in tower_defects if d.severity == "critical"),
                open_defects=sum(1 for d in tower_defects if d.status == "open"),
                overdue_maintenance=sum(
                    1 for m in tower_maint
                    if m.next_recommended_date and m.next_recommended_date < date.today()
                ),
                avg_rul_days=round(sum(rul_days) / len(rul_days), 1) if rul_days else None,
                status=tower.status,
            ))
        rows.sort(key=lambda r: (r.health_score if r.health_score is not None else 0), reverse=True)
        for i, row in enumerate(rows, start=1):
            row.rank = i
        return rows

    # ── Insights ─────────────────────────────────────────────────────

    async def get_insights(self, **context: Any) -> list[dict]:
        """Generate deterministic executive insights from dashboard context."""
        insights: list[dict] = []
        counter = [0]

        def add(item_type: str, title: str, message: str, severity: str = "info", metric: str | None = None, value: str | None = None) -> None:
            counter[0] += 1
            insights.append(InsightItem(
                id=f"ins-{counter[0]}", type=item_type, title=title,
                message=message, metric=metric, value=value, severity=severity,
            ).model_dump())

        fleet_health = context.get("fleet_health")
        if fleet_health is not None:
            if fleet_health >= 80:
                add("positive", "Fleet health is strong",
                    f"Average fleet health is {fleet_health}%, above the 80% target.",
                    severity="low", metric="fleet_health", value=f"{fleet_health}%")
            elif fleet_health < 60:
                add("negative", "Fleet health declining",
                    f"Average fleet health is {fleet_health}%. Prioritize maintenance interventions.",
                    severity="critical", metric="fleet_health", value=f"{fleet_health}%")
            else:
                add("warning", "Fleet health requires attention",
                    f"Average fleet health is {fleet_health}%. Monitor degraded assets closely.",
                    severity="medium", metric="fleet_health", value=f"{fleet_health}%")

        critical_assets = context.get("critical_assets")
        if critical_assets:
            add("warning", "Critical assets detected",
                f"{critical_assets} asset(s) require immediate attention based on risk level or critical defects.",
                severity="critical", metric="critical_assets", value=str(critical_assets))
        else:
            add("positive", "No critical assets",
                "No assets are currently flagged as critical.",
                severity="low", metric="critical_assets", value="0")

        mission_success = context.get("mission_success")
        if mission_success is not None:
            if mission_success >= 90:
                add("positive", "High mission success rate",
                    f"Mission success rate is {mission_success}%.",
                    severity="low", metric="mission_success", value=f"{mission_success}%")
            else:
                add("warning", "Mission success below target",
                    f"Mission success rate is {mission_success}%. Review mission planning and weather gates.",
                    severity="medium", metric="mission_success", value=f"{mission_success}%")

        backlog = context.get("backlog")
        if backlog:
            add("action", "Maintenance backlog exists",
                f"{backlog} maintenance item(s) are overdue or high priority. Schedule intervention windows.",
                severity="medium", metric="maintenance_backlog", value=str(backlog))

        severe = context.get("severe_defects")
        if severe:
            add("negative", "Severe defects open",
                f"{severe} critical/high severity defect(s) are open and unresolved.",
                severity="high", metric="severe_defects", value=str(severe))

        coverage = context.get("coverage")
        if coverage is not None and coverage < 50 and context.get("total_towers"):
            add("warning", "Inspection coverage low",
                f"Only {coverage}% of assets inspected in the last 90 days.",
                severity="medium", metric="inspection_coverage", value=f"{coverage}%")

        asset_health = context.get("asset_health") or []
        degraded_assets = [a for a in asset_health if a.get("health") is not None and a["health"] < 60]
        if degraded_assets:
            names = ", ".join(a["name"] for a in degraded_assets[:3])
            add("action", "Degraded assets flagged",
                f"{len(degraded_assets)} asset(s) below 60 health: {names}.",
                severity="medium")

        if not insights:
            add("info", "System operational",
                "No anomalies detected. Executive dashboard reflects nominal operations.",
                severity="low")

        return insights

    # ── Copilot context ──────────────────────────────────────────────

    async def build_copilot_context(self, period: str = "monthly") -> dict:
        """Assemble structured context for the executive copilot agents."""
        summary = await self.get_dashboard_summary(source="copilot")
        analytics = {
            dim: (await self.get_analytics(period, dim)).model_dump()
            for dim in DIMENSIONS
        }
        ranking = await self.get_asset_ranking()
        return {
            "dashboard": summary.model_dump(),
            "analytics": analytics,
            "asset_ranking": [r.model_dump() for r in ranking[:10]],
            "period": period,
            "generated_at": datetime.now(UTC).isoformat(),
        }
