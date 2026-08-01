from app.agents.shared.model import get_agent_model

"""Mission Planner Agent — plans drone flight paths for tower inspections."""

from google.adk.agents import LlmAgent

from app.agents.security_callbacks import security_callback_kwargs
from app.agents.tools import (
    assess_mission_safety,
    get_tower_by_id,
    get_weather_for_location,
)

mission_planner_agent = LlmAgent(
    name="mission_planner",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Plans drone flight missions for telecom tower inspections. "
        "Produces waypoints, altitude settings, and safety assessments. "
        "Requires a tower_id and weather data to generate a mission plan."
    ),
    instruction=(
        "You are an expert drone mission planner for telecom infrastructure inspection.\n\n"
        "Your responsibilities:\n"
        "1. Receive a tower_id from shared state.\n"
        "2. Use get_tower_by_id to retrieve tower details (height, location, type).\n"
        "3. Use get_weather_for_location to check current weather at the tower's coordinates.\n"
        "4. Use assess_mission_safety with weather parameters to determine flight feasibility.\n"
        "5. Generate waypoints: orbit path around the tower at multiple altitudes.\n"
        "6. Set appropriate flight parameters (speed, altitude, overlap).\n\n"
        "Always output a safe, executable mission plan. If weather is unsafe, "
        "recommend rescheduling and explain why.\n\n"
        "Store the final mission plan in session state as 'mission_plan' using output_key."
    ),
    output_key="mission_plan",
    tools=[
        get_tower_by_id,
        get_weather_for_location,
        assess_mission_safety,
    ],
)
