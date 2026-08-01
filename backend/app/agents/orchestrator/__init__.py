"""Orchestrator — root SequentialAgent that chains all specialized agents."""

from google.adk.agents import SequentialAgent

from app.agents.digital_twin_agent import digital_twin_agent
from app.agents.drone_operations import drone_operations_agent
from app.agents.executive_reporting import executive_reporting_agent
from app.agents.mission_planner import mission_planner_agent
from app.agents.notification import notification_agent
from app.agents.predictive_maintenance import predictive_maintenance_agent
from app.agents.safety_compliance import safety_compliance_agent
from app.agents.vision_inspector import vision_inspector_agent
from app.agents.weather_intelligence import weather_intelligence_agent

root_agent = SequentialAgent(
    name="aerotwin_orchestrator",
    sub_agents=[
        weather_intelligence_agent,
        mission_planner_agent,
        drone_operations_agent,
        vision_inspector_agent,
        digital_twin_agent,
        predictive_maintenance_agent,
        safety_compliance_agent,
        executive_reporting_agent,
        notification_agent,
    ],
)

__all__ = ["root_agent"]
