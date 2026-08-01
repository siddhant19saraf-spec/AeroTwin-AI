"""AeroTwin AI — Agent Inspection Workflow Example.

Demonstrates how the ADK orchestrator coordinates agents during
an inspection workflow. This is a conceptual example showing
the tool dispatch and collaboration pattern.

Requires: AeroTwin API + ADK runtime
"""

from dataclasses import dataclass


@dataclass
class DefectResult:
    """Result from the Vision Agent."""
    class_name: str
    confidence: float
    severity: str
    bbox: list[float]
    recommendation: str


@dataclass
class PredictionResult:
    """Result from the Prediction Agent."""
    rul_days: int
    confidence_interval: list[int]
    health_score: float
    is_anomaly: bool


@dataclass
class TwinResult:
    """Result from the Digital Twin Agent."""
    status: str
    version: int
    defects_overlayed: int


@dataclass
class WorkflowResult:
    """Final inspection workflow result."""
    tower_id: str
    defects: list[DefectResult]
    prediction: PredictionResult
    twin: TwinResult
    recommendation: str


async def run_inspection_workflow(tower_id: str, image_url: str):
    """
    Simulate a full inspection workflow via ADK agents.

    In production, this is orchestrated by the ADK Orchestrator Agent.
    This example shows the logical flow.
    """
    from app.agents.vision_agent import VisionAgent
    from app.agents.prediction_agent import PredictionAgent
    from app.agents.digital_twin_agent import DigitalTwinAgent
    from app.agents.workflow_agent import WorkflowAgent

    # Step 1: Orchestrator delegates to Vision Agent
    vision = VisionAgent()
    defects = await vision.analyze_inspection_image(
        image_url=image_url,
        tower_id=tower_id,
        confidence_threshold=0.5,
    )
    print(f"  [Vision Agent] Found {len(defects)} defects")

    # Step 2: Orchestrator delegates to Prediction Agent
    prediction = PredictionAgent()
    forecast = await prediction.forecast_remaining_useful_life(
        tower_id=tower_id,
        horizon_days=90,
    )
    print(f"  [Prediction Agent] RUL: {forecast.rul_days} days")

    # Step 3: Orchestrator delegates to Digital Twin Agent
    twin_agent = DigitalTwinAgent()
    twin_state = await twin_agent.sync_turbine_state(
        tower_id=tower_id,
        force=False,
    )
    print(f"  [Digital Twin Agent] Twin synced (v{twin_state.version})")

    # Step 4: Orchestrator delegates to Workflow Agent
    workflow = WorkflowAgent()
    maintenance_plan = await workflow.generate_maintenance_plan(
        tower_id=tower_id,
        horizon_days=90,
    )
    print(f"  [Workflow Agent] Plan: {maintenance_plan.recommendation}")

    # Step 5: Orchestrator aggregates results
    return WorkflowResult(
        tower_id=tower_id,
        defects=defects,
        prediction=forecast,
        twin=twin_state,
        recommendation=maintenance_plan.recommendation,
    )
