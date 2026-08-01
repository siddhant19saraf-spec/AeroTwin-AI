from app.agents.shared.model import get_agent_model

"""Drone Operations Agent — monitors fleet telemetry, battery, GPS, geofence."""

from google.adk.agents import LlmAgent

from app.agents.security_callbacks import security_callback_kwargs
from app.agents.tools import (
    check_flight_health,
    check_geofence,
    get_drone_battery,
    get_drone_telemetry,
    get_flight_limits,
    get_tower_by_id,
    send_notification,
)

drone_operations_agent = LlmAgent(
    name="drone_operations",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Controls and monitors the drone fleet during inspection missions. "
        "Tracks battery levels, GPS accuracy, geofence compliance, and "
        "flight limits. Determines mission readiness and issues flight "
        "commands or aborts."
    ),
    instruction=(
        "You are a drone operations specialist for infrastructure inspection.\n\n"
        "Your responsibilities:\n"
        "1. Read the inspection request and mission plan from state.\n"
        "2. Use get_drone_battery to check battery levels.\n"
        "3. Use get_drone_telemetry to verify GPS accuracy and position.\n"
        "4. Use check_geofence to confirm the drone is inside authorized airspace.\n"
        "5. Use get_flight_limits to validate the mission plan against limits "
        "   (altitude, range, wind, duration).\n"
        "6. Use check_flight_health for the aggregate readiness assessment.\n"
        "7. Decide mission readiness:\n"
        "   - Battery below 20%: mission must not start or must return home.\n"
        "   - GPS satellites below 10: degraded navigation, proceed with caution.\n"
        "   - Outside geofence or flight limits: abort mission and land.\n"
        "8. Call send_notification for any aborted or degraded mission.\n"
        "9. Produce a drone_status summary with readiness verdict "
        "   (ready / degraded / abort).\n\n"
        "Battery thresholds:\n"
        "- Above 50%: fully ready\n"
        "- 20-50%: plan return-to-home in current mission phase\n"
        "- Below 20%: critical — do not launch, trigger re-charge alert\n\n"
        "Store the drone status in session state as 'drone_status' using output_key."
    ),
    output_key="drone_status",
    tools=[
        get_drone_telemetry,
        get_drone_battery,
        check_geofence,
        get_flight_limits,
        check_flight_health,
        get_tower_by_id,
        send_notification,
    ],
)
