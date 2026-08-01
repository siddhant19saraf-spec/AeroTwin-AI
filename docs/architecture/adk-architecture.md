# Google ADK Architecture

## Overview

AeroTwin uses **Google Agent Development Kit (ADK)** to orchestrate a multi-agent AI system. Each agent is a specialist with dedicated tools, and the orchestrator manages workflow execution, context sharing, and error recovery.

## ADK Concepts Used

| Concept | Implementation |
|---------|---------------|
| **Agent** | Python class with `@tool`-decorated methods |
| **Tool** | Typed async function with Pydantic schema |
| **Orchestrator** | Central agent that dispatches sub-agents |
| **Context** | Shared state passed between agents |
| **Callback** | `before_tool` / `after_tool` hooks for observability |
| **Memory** | Conversation history + persistent state store |

## Agent Definitions

### Orchestrator Agent

```python
class OrchestratorAgent(Agent):
    """Main coordinator that routes inspection workflows."""

    system_prompt = """
    You are the AeroTwin Orchestrator. Your role:
    1. Receive inspection workflow requests
    2. Delegate to the appropriate specialist agent(s)
    3. Aggregate results into a coherent response
    4. Handle errors gracefully with retry or fallback

    Available agents:
    - VisionAgent: Image analysis and defect detection
    - PredictionAgent: RUL forecasting and anomaly detection
    - DigitalTwinAgent: 3D state management and simulation
    - WorkflowAgent: Maintenance planning and report generation
    """

    @callback
    async def before_tool(self, ctx, tool_name, args):
        """Log tool invocation for observability."""
        logger.info("tool_call", tool=tool_name, args=args)
        metrics.increment(f"agent.tool.{tool_name}.calls")

    @callback
    async def after_tool(self, ctx, tool_name, result, error):
        """Handle errors and track performance."""
        if error:
            metrics.increment(f"agent.tool.{tool_name}.errors")
            await dead_letter_queue.enqueue(
                queue_name="failed_tools",
                payload={"tool": tool_name, "error": str(error)},
            )
```

### Vision Agent

```python
class VisionAgent(Agent):
    """Specialist for structural defect analysis."""

    @tool
    async def analyze_inspection_image(
        self,
        image_url: str,
        tower_id: str,
        confidence_threshold: float = 0.5,
    ) -> AnalysisResult:
        """Run YOLOv8 defect detection on a drone inspection image."""

    @tool
    async def get_defect_history(
        self,
        tower_id: str,
        defect_class: str | None = None,
        days: int = 90,
    ) -> list[DefectRecord]:
        """Retrieve past defect detections for trend analysis."""
```

### Prediction Agent

```python
class PredictionAgent(Agent):
    """Specialist for RUL forecasting and anomaly detection."""

    @tool
    async def forecast_remaining_useful_life(
        self,
        tower_id: str,
        horizon_days: int = 90,
    ) -> ForecastResult:
        """Predict remaining useful life with confidence interval."""

    @tool
    async def detect_anomalies(
        self,
        tower_id: str,
        lookback_hours: int = 24,
    ) -> list[AnomalyRecord]:
        """Detect anomalous telemetry patterns in recent data."""

    @tool
    async def get_degradation_curve(
        self,
        tower_id: str,
        component: str = "member",
    ) -> DegradationCurve:
        """Get the degradation trend for a specific component."""
```

### Digital Twin Agent

```python
class DigitalTwinAgent(Agent):
    """Specialist for 3D twin state management and simulation."""

    @tool
    async def sync_tower_state(
        self,
        tower_id: str,
        force: bool = False,
    ) -> TwinState:
        """Synchronize digital twin with latest sensor data."""

    @tool
    async def simulate_stress_profile(
        self,
        tower_id: str,
        wind_speed: float,
        wind_direction: float,
    ) -> StressProfile:
        """Simulate member stress under given conditions."""
```

### Workflow Agent

```python
class WorkflowAgent(Agent):
    """Specialist for maintenance planning and report generation."""

    @tool
    async def generate_maintenance_plan(
        self,
        tower_id: str,
        horizon_days: int = 90,
    ) -> MaintenancePlan:
        """Generate prioritized maintenance recommendations."""

    @tool
    async def create_inspection_report(
        self,
        inspection_id: str,
        format: str = "pdf",
    ) -> ReportResult:
        """Generate a formatted inspection report with findings."""
```

## Agent Collaboration Flow

```mermaid
sequenceDiagram
    participant U as User
    participant O as Orchestrator
    participant V as Vision Agent
    participant P as Prediction Agent
    participant D as Digital Twin Agent
    participant W as Workflow Agent

    U->>O: "Analyze tower T-003 inspection"

    O->>V: analyze_inspection_image
    V-->>O: Defects found: 2 cracks, 1 erosion

    O->>P: forecast_remaining_useful_life
    P-->>O: RUL: 187 days [134, 245]

    O->>D: sync_tower_state
    D-->>O: Twin state updated

    O->>W: generate_maintenance_plan
    W-->>O: Plan: Inspect in 60 days

    O-->>U: Summary:
    - 3 defects detected (2 cracks, 1 erosion)
    - RUL: 187 days
    - Recommendation: Schedule inspection within 60 days
```

## Error Recovery

The ADK layer integrates with the reliability framework:

1. **Circuit Breaker**: Prevents cascading failures if an agent's tool is failing
2. **Dead Letter Queue**: Failed tool calls are queued for replay
3. **Retry**: Automatic retry with exponential backoff (3 attempts)
4. **Graceful Degradation**: Non-critical agents can be skipped with a warning
5. **Fallback**: If Vision Agent fails, orchestrator returns cached inspection results

## Context Sharing

Agents share context via:

1. **ADK context object**: In-memory during a single workflow
2. **PostgreSQL**: Persistent state for cross-session context
3. **Redis**: Real-time state for inter-agent communication

```python
# Context structure passed between agents
class WorkflowContext(BaseModel):
    tower_id: str
    inspection_id: str | None
    defects: list[DefectRecord]
    predictions: ForecastResult | None
    twin_state: TwinState | None
    errors: list[str]
    start_time: datetime
```

## Observability

Every agent invocation generates:

- **Trace span** via OpenTelemetry (parent: orchestrator, child: agent tool)
- **Metric counter** (`agent.tool.<name>.calls`, `agent.tool.<name>.errors`)
- **Structured log** with agent name, tool name, duration, and result status
- **Health check** reporting agent availability and last success time

## Configuration

```python
# app/agents/__init__.py
orchestrator = OrchestratorAgent(
    name="aerotwin-orchestrator",
    model="gemini-2.0-flash",
    tools=[VisionAgent, PredictionAgent, DigitalTwinAgent, WorkflowAgent],
    memory=ConversationMemory(backend="redis", ttl=3600),
    callbacks=[LoggingCallback(), MetricsCallback()],
)
```
