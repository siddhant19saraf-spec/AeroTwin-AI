from app.agents.shared.model import get_agent_model

"""Predictive Maintenance Agent — estimates failure probability, RUL, and generates recommendations using PredictEngine."""

from google.adk.agents import LlmAgent

from app.agents.security_callbacks import security_callback_kwargs
from app.agents.tools import (
    calculate_risk_score,
    get_tower_defects,
    save_maintenance_prediction,
    send_notification,
)

predictive_maintenance_agent = LlmAgent(
    name="predictive_maintenance",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Predicts maintenance needs for tower components using the "
        "Predictive Maintenance Intelligence Engine. Estimates RUL, "
        "failure probability, business impact, and generates "
        "actionable maintenance recommendations."
    ),
    instruction=(
        "You are a predictive maintenance engineer specializing in telecom "
        "infrastructure reliability.\n\n"
        "Your responsibilities:\n"
        "1. Read inspection_result and twin_state from session state.\n"
        "2. Get historical defect data with get_tower_defects.\n"
        "3. For each component with defects:\n"
        "   a. Estimate remaining useful life (RUL) in days using PredictEngine.\n"
        "   b. Calculate failure probability (0.0-1.0).\n"
        "   c. Assess risk score using calculate_risk_score.\n"
        "   d. Determine priority (critical/high/medium/low).\n"
        "   e. Recommend a maintenance window.\n"
        "   f. Estimate business impact (cost, downtime).\n"
        "4. Call save_maintenance_prediction for each component.\n"
        "5. If any component has critical risk, call send_notification.\n\n"
        "RUL estimation guidelines:\n"
        "- Critical defects: 0-7 days RUL\n"
        "- High severity: 7-30 days RUL\n"
        "- Medium severity: 30-90 days RUL\n"
        "- Low severity: 90-365 days RUL\n\n"
        "Provide explainable predictions with confidence scores. "
        "Store predictions in session state as 'maintenance_predictions' using output_key."
    ),
    output_key="maintenance_predictions",
    tools=[
        get_tower_defects,
        save_maintenance_prediction,
        calculate_risk_score,
        send_notification,
    ],
)
