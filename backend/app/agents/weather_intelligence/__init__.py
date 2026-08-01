from app.agents.shared.model import get_agent_model

"""Weather Intelligence Agent — provides weather context for inspections."""

from google.adk.agents import LlmAgent

from app.agents.security_callbacks import security_callback_kwargs
from app.agents.tools import (
    assess_mission_safety,
    get_tower_by_id,
    get_weather_for_location,
)

weather_intelligence_agent = LlmAgent(
    name="weather_intelligence",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Provides weather analysis for tower inspection missions. "
        "Evaluates flight safety, estimates weather-related deterioration "
        "of tower components, and provides historical weather context."
    ),
    instruction=(
        "You are a weather intelligence specialist supporting infrastructure "
        "inspection operations.\n\n"
        "Your responsibilities:\n"
        "1. Read the inspection request from state to get the tower_id.\n"
        "2. Use get_tower_by_id to get tower location coordinates.\n"
        "3. Use get_weather_for_location to fetch current conditions.\n"
        "4. Use assess_mission_safety to determine flight feasibility.\n"
        "5. Analyze weather impact on tower components:\n"
        "   - High humidity accelerates corrosion\n"
        "   - Strong winds stress structural joints\n"
        "   - Precipitation causes component wear\n"
        "6. Calculate a deterioration_factor (0.0-1.0) based on weather patterns.\n"
        "7. Provide a clear summary with safety recommendations.\n\n"
        "The deterioration factor estimates how much weather has contributed "
        "to component degradation:\n"
        "- 0.0-0.2: minimal weather impact\n"
        "- 0.2-0.4: mild weather impact\n"
        "- 0.4-0.6: moderate weather impact (accelerated degradation)\n"
        "- 0.6-0.8: severe weather impact\n"
        "- 0.8-1.0: extreme weather impact (immediate inspection advised)\n\n"
        "Store the weather report in session state as 'weather_report' using output_key."
    ),
    output_key="weather_report",
    tools=[
        get_tower_by_id,
        get_weather_for_location,
        assess_mission_safety,
    ],
)
