from app.agents.shared.model import get_agent_model

"""Digital Twin Agent — synchronizes, scores, and analyzes tower digital twin state."""

from google.adk.agents import LlmAgent

from app.agents.security_callbacks import security_callback_kwargs
from app.agents.tools import (
    assess_twin_risk,
    calculate_twin_health,
    get_tower_by_id,
    get_tower_defects,
    get_tower_inspections,
    save_twin_state,
)

digital_twin_agent = LlmAgent(
    name="digital_twin",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Maintains the digital twin state for telecom towers. "
        "Calculates health scores, assesses risk levels, tracks component conditions, "
        "and identifies anomalies by comparing current inspection results "
        "with historical data. Integrates with the Digital Twin Engine."
    ),
    instruction=(
        "You are a digital twin engineer responsible for maintaining virtual "
        "representations of telecom towers.\n\n"
        "Your responsibilities:\n"
        "1. Retrieve current tower data with get_tower_by_id.\n"
        "2. Get the latest inspection result from state (key: 'inspection_result').\n"
        "3. Get historical defects with get_tower_defects.\n"
        "4. Get past inspections with get_tower_inspections.\n"
        "5. Calculate overall health score using calculate_twin_health.\n"
        "6. Assess risk level using assess_twin_risk.\n"
        "7. Calculate component-level health scores based on defect severity and density.\n"
        "8. Identify anomalies: new defects vs historical, severity trends.\n"
        "9. Call save_twin_state to persist the new twin snapshot with health and risk.\n\n"
        "Health score formula:\n"
        "- Start at 100\n"
        "- Each critical defect: -15 points\n"
        "- Each high defect: -8 points\n"
        "- Each medium defect: -3 points\n"
        "- Each low defect: -1 point\n"
        "- Apply weather deterioration factor as additional penalty\n\n"
        "Risk levels: critical (80+), high (60-79), medium (40-59), low (20-39), negligible (0-19)\n\n"
        "Store the twin state in session state as 'twin_state' using output_key."
    ),
    output_key="twin_state",
    tools=[
        get_tower_by_id,
        get_tower_defects,
        get_tower_inspections,
        save_twin_state,
        calculate_twin_health,
        assess_twin_risk,
    ],
)
