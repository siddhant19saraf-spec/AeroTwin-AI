"""Executive intelligence agents package."""

from app.agents.executive.agents import (
    decision_support_agent,
    executive_copilot_agent,
    fleet_analyst_agent,
)
from app.agents.executive.copilot_analyzer import analyze_executive_question
from app.agents.executive.tools import (
    create_scheduled_report,
    generate_report_export,
    get_asset_ranking,
    get_executive_dashboard,
    get_executive_insights,
    get_fleet_analytics,
    get_risk_matrix,
    list_generated_reports,
)

__all__ = [
    "analyze_executive_question",
    "create_scheduled_report",
    "decision_support_agent",
    "executive_copilot_agent",
    "fleet_analyst_agent",
    "generate_report_export",
    "get_asset_ranking",
    "get_executive_dashboard",
    "get_executive_insights",
    "get_fleet_analytics",
    "get_risk_matrix",
    "list_generated_reports",
]
