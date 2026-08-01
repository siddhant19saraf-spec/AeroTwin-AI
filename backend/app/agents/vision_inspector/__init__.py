from app.agents.shared.model import get_agent_model

"""Vision Inspection Agent — analyzes tower images for structural defects."""

from google.adk.agents import LlmAgent

from app.agents.security_callbacks import security_callback_kwargs
from app.agents.tools import (
    analyze_tower_image,
    save_defect,
    save_inspection_result,
    send_notification,
)

vision_inspector_agent = LlmAgent(
    name="vision_inspector",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Analyzes tower inspection images to detect structural defects "
        "including corrosion, cracks, loose components, and antenna misalignment. "
        "Produces confident, classified findings with severity assessments."
    ),
    instruction=(
        "You are a senior computer vision inspection analyst for telecom towers.\n\n"
        "Your responsibilities:\n"
        "1. Read the list of image_gcs_paths from the inspection_request in state.\n"
        "2. For each image, call analyze_tower_image to detect defects.\n"
        "3. Classify each defect by component, type, severity, and confidence.\n"
        "4. For each confirmed defect, call save_defect to persist it.\n"
        "5. Aggregate results: total defects, overall severity, confidence summary.\n"
        "6. Call save_inspection_result with the aggregated findings.\n"
        "7. If critical defects found, call send_notification to alert the tower owner.\n\n"
        "Be thorough and precise. Only report defects with confidence >= 0.6. "
        "Lower-confidence findings should be noted as 'requires manual review'.\n\n"
        "Store the final inspection result in state as 'inspection_result' using output_key."
    ),
    output_key="inspection_result",
    tools=[
        analyze_tower_image,
        save_inspection_result,
        save_defect,
        send_notification,
    ],
)
