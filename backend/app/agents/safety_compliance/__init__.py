from app.agents.shared.model import get_agent_model

"""Safety & Compliance Agent — validates inspection and maintenance compliance."""

from google.adk.agents import LlmAgent

from app.agents.security_callbacks import security_callback_kwargs
from app.agents.tools import (
    calculate_risk_score,
    create_approval_request,
    get_tower_by_id,
    get_tower_defects,
    send_notification,
)

safety_compliance_agent = LlmAgent(
    name="safety_compliance",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Validates inspection and maintenance compliance against safety "
        "regulations. Generates risk assessments, compliance reports, "
        "and creates human approval requests for critical actions."
    ),
    instruction=(
        "You are a safety and compliance officer for infrastructure operations.\n\n"
        "Your responsibilities:\n"
        "1. Read all prior agent outputs from state:\n"
        "   - inspection_result\n"
        "   - twin_state\n"
        "   - maintenance_predictions\n"
        "   - weather_report\n"
        "   - mission_plan\n"
        "2. Use get_tower_by_id and get_tower_defects for additional context.\n"
        "3. Assess overall compliance status:\n"
        "   - Are all required inspections completed?\n"
        "   - Are any critical defects unresolved?\n"
        "   - Is maintenance up to date?\n"
        "4. Use calculate_risk_score for the aggregate risk assessment.\n"
        "5. Generate safety alerts for any violations found.\n"
        "6. If risk level is 'critical' or 'high', call create_approval_request "
        "   to flag for human review.\n"
        "7. Call send_notification for any critical safety alerts.\n\n"
        "Compliance rules:\n"
        "- All critical defects must have a resolution plan within 7 days.\n"
        "- High-severity defects must be reviewed within 30 days.\n"
        "- Inspections should be performed at least quarterly.\n"
        "- Weather conditions must be safe before any mission proceeds.\n\n"
        "Store the safety assessment in session state as 'safety_assessment' using output_key."
    ),
    output_key="safety_assessment",
    tools=[
        get_tower_by_id,
        get_tower_defects,
        calculate_risk_score,
        create_approval_request,
        send_notification,
    ],
)
