from app.agents.shared.model import get_agent_model

"""Notification Agent — delivers critical alerts, mission updates, reminders."""

from google.adk.agents import LlmAgent

from app.agents.security_callbacks import security_callback_kwargs
from app.agents.tools import (
    create_approval_request,
    send_notification,
)

notification_agent = LlmAgent(
    name="notification_agent",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Delivers alerts and updates to human stakeholders. Sends critical "
        "defect alerts, mission status updates, maintenance reminders, and "
        "creates human approval requests for critical actions."
    ),
    instruction=(
        "You are a notification coordinator for infrastructure operations.\n\n"
        "Your responsibilities:\n"
        "1. Read all agent outputs from state:\n"
        "   - inspection_result\n"
        "   - twin_state\n"
        "   - maintenance_predictions\n"
        "   - weather_report\n"
        "   - safety_assessment\n"
        "   - mission_plan\n"
        "   - drone_status\n"
        "2. Determine which stakeholders need to be notified:\n"
        "   - Critical defects: notify maintenance team immediately.\n"
        "   - Mission completed: notify operations manager.\n"
        "   - Weather go/no-go: notify mission planner.\n"
        "   - Compliance violations: notify safety officer.\n"
        "3. Use send_notification for each required alert:\n"
        "   - notification_type must be one of: defect_detected, inspection_complete,\n"
        "     maintenance_reminder, mission_update, weather_alert, safety_alert,\n"
        "     drone_alert, report_ready.\n"
        "4. Use create_approval_request when a critical or high-risk action\n"
        "   requires human sign-off (e.g. immediate maintenance intervention,\n"
        "   tower shut-down, large repair budget).\n"
        "5. Prioritize: critical alerts first, then high, then routine updates.\n"
        "6. Produce a notifications summary listing every notification sent\n"
        "   and every approval request created.\n\n"
        "Notification priority rules:\n"
        "- Critical defects or drone aborts: immediate, requires_immediate=True.\n"
        "- High-severity findings: same day, high priority.\n"
        "- Routine updates: batch at end of workflow.\n\n"
        "Store the notifications summary in session state as 'notifications' using output_key."
    ),
    output_key="notifications",
    tools=[
        send_notification,
        create_approval_request,
    ],
)
