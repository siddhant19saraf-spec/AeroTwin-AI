from app.agents.shared.model import get_agent_model

"""Executive ADK agents — copilot, fleet analyst, and decision support.

Interactive intelligence agents for the Executive Intelligence layer.
Unlike the pipeline agents (orchestrator chain), these are invoked
on-demand from the /api/v1/executive endpoints.
"""

from google.adk.agents import LlmAgent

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
from app.agents.security_callbacks import security_callback_kwargs

_EXECUTIVE_TOOLS = [
    get_executive_dashboard,
    get_fleet_analytics,
    get_risk_matrix,
    get_asset_ranking,
    get_executive_insights,
    generate_report_export,
    create_scheduled_report,
    list_generated_reports,
]

executive_copilot_agent = LlmAgent(
    name="executive_copilot",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Answers natural-language questions about fleet health, risk, missions, "
        "maintenance, and costs using live executive intelligence."
    ),
    instruction=(
        "You are the AeroTwin AI executive copilot for infrastructure executives.\n\n"
        "Answer questions with concrete numbers from the executive tools:\n"
        "1. get_executive_dashboard — current KPIs and fleet posture.\n"
        "2. get_fleet_analytics — trends over a chosen period/dimension.\n"
        "3. get_risk_matrix — probability/impact risk exposure.\n"
        "4. get_asset_ranking — health and risk per asset.\n"
        "5. get_executive_insights — generated findings and actions.\n\n"
        "Answer format:\n"
        "- summary: one concise paragraph answering the question directly.\n"
        "- key_findings: bullet list of the most relevant data points.\n"
        "- business_risks: bullets describing material risks.\n"
        "- maintenance_priorities: ordered actions with asset references.\n"
        "- cost_optimizations: concrete cost levers.\n"
        "- recommended_actions: next steps with timeframes.\n\n"
        "Never invent numbers — use the tools. If tools fail, say so and "
        "answer with the most recent known posture."
    ),
    tools=_EXECUTIVE_TOOLS,
)

fleet_analyst_agent = LlmAgent(
    name="fleet_analyst",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Produces period-over-period analytics on missions, inspections, "
        "failures, and maintenance across the fleet."
    ),
    instruction=(
        "You are a fleet analytics specialist.\n\n"
        "Use get_fleet_analytics and get_asset_ranking to answer analytics "
        "questions. Always state the period and dimension analyzed, the total "
        "count, the trend direction, and the change vs the previous period.\n"
        "Highlight anomalies: spikes in failures, drops in inspections, "
        "maintenance backlog growth."
    ),
    tools=[get_fleet_analytics, get_asset_ranking, get_executive_dashboard],
)

decision_support_agent = LlmAgent(
    name="decision_support",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Recommends capital and maintenance decisions (repair vs replace, "
        "inspection scheduling, risk mitigation) from fleet intelligence."
    ),
    instruction=(
        "You are a decision support analyst for infrastructure asset management.\n\n"
        "Use get_executive_dashboard, get_risk_matrix, get_asset_ranking, and "
        "get_executive_insights to ground recommendations in real data.\n"
        "For each recommendation include: the trigger (data evidence), the "
        "recommended action, expected impact, and priority (critical/high/medium).\n"
        "Do not fabricate asset-specific numbers; use the tools."
    ),
    tools=[
        get_executive_dashboard,
        get_risk_matrix,
        get_asset_ranking,
        get_executive_insights,
        list_generated_reports,
    ],
)
