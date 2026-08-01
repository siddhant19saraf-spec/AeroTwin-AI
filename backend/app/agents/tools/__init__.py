"""Tool registry — exports all tool functions for ADK agents."""

from app.agents.tools.database_tools import (
    assess_twin_risk,
    calculate_twin_health,
    get_tower_by_id,
    get_tower_defects,
    get_tower_inspections,
    save_defect,
    save_inspection_result,
    save_maintenance_prediction,
    save_report,
    save_twin_state,
)
from app.agents.tools.drone_tools import (
    check_flight_health,
    check_geofence,
    get_drone_battery,
    get_drone_telemetry,
    get_flight_limits,
)
from app.agents.tools.image_tools import analyze_tower_image
from app.agents.tools.notification_tools import create_approval_request, send_notification
from app.agents.tools.report_tools import generate_executive_summary, generate_pdf_report
from app.agents.tools.risk_tools import assess_mission_safety, calculate_risk_score
from app.agents.tools.weather_tools import get_weather_for_location

__all__ = [
    "analyze_tower_image",
    "assess_mission_safety",
    "assess_twin_risk",
    "calculate_risk_score",
    "calculate_twin_health",
    "check_flight_health",
    "check_geofence",
    "create_approval_request",
    "generate_executive_summary",
    "generate_pdf_report",
    "get_drone_battery",
    "get_drone_telemetry",
    "get_flight_limits",
    "get_tower_by_id",
    "get_tower_defects",
    "get_tower_inspections",
    "get_weather_for_location",
    "save_defect",
    "save_inspection_result",
    "save_maintenance_prediction",
    "save_report",
    "save_twin_state",
    "send_notification",
]
