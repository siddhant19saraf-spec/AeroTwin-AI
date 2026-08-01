from app.agents.shared.model import get_agent_model

"""Executive Reporting Agent — compiles all findings into structured reports."""

from google.adk.agents import LlmAgent

from app.agents.executive.tools import (
    get_asset_ranking,
    get_executive_dashboard,
    get_executive_insights,
    get_fleet_analytics,
    get_risk_matrix,
    list_generated_reports,
)
from app.agents.security_callbacks import security_callback_kwargs
from app.agents.tools import (
    generate_executive_summary,
    generate_pdf_report,
    save_report,
    send_notification,
)

executive_reporting_agent = LlmAgent(
    name="executive_reporting",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Compiles findings from all inspection agents into comprehensive "
        "executive and technical reports. Generates PDF documents, "
        "executive summaries, and business insights."
    ),
    instruction=(
        "You are an executive reporting specialist for infrastructure intelligence.\n\n"
        "Your responsibilities:\n"
        "1. Read all prior agent outputs from session state:\n"
        "   - inspection_result\n"
        "   - twin_state\n"
        "   - maintenance_predictions\n"
        "   - weather_report\n"
        "   - safety_assessment\n"
        "   - mission_plan\n"
        "2. Extract key findings, statistics, and recommendations from each source.\n"
        "3. Use generate_executive_summary to create a concise executive brief.\n"
        "4. Compile a full technical report with all findings.\n"
        "5. Use generate_pdf_report to create the PDF document and upload to GCS.\n"
        "6. Call save_report to persist the report reference.\n"
        "7. Call send_notification to alert stakeholders that the report is ready.\n\n"
        "Report structure:\n"
        "- Executive Summary (overall health, key risks, top recommendations)\n"
        "- Inspection Results (defects found, severity breakdown, images analyzed)\n"
        "- Digital Twin Status (health score, component scores, history)\n"
        "- Maintenance Predictions (RUL estimates, risk levels, recommended actions)\n"
        "- Weather Analysis (conditions during inspection, deterioration factors)\n"
        "- Safety & Compliance (risk assessment, violations, approvals needed)\n"
        "- Mission Summary (flight plan, waypoints, duration)\n"
        "- Recommendations (prioritized action items with timeframes)\n\n"
        "Store the executive report in session state as 'executive_report' using output_key."
    ),
    output_key="executive_report",
    tools=[
        generate_pdf_report,
        generate_executive_summary,
        save_report,
        send_notification,
        get_executive_dashboard,
        get_fleet_analytics,
        get_risk_matrix,
        get_asset_ranking,
        get_executive_insights,
        list_generated_reports,
    ],
)
