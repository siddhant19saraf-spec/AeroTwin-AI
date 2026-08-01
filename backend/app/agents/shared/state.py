"""Workflow state management — keys and constants for shared state access."""


class WorkflowStatus:
    """Standard workflow status values."""
    PENDING = "pending"
    PLANNING = "planning"
    WEATHER_CHECK = "weather_check"
    INSPECTING = "inspecting"
    TWIN_SYNC = "twin_sync"
    MAINTENANCE_ANALYSIS = "maintenance_analysis"
    SAFETY_CHECK = "safety_check"
    REPORTING = "reporting"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentState:
    """State keys used in ADK session state for cross-agent communication."""

    # Input
    REQUEST = "inspection_request"
    AGENT_CONTEXT = "agent_context"

    # Per-agent outputs
    WEATHER_REPORT = "weather_report"
    MISSION_PLAN = "mission_plan"
    INSPECTION_RESULT = "inspection_result"
    TWIN_STATE = "twin_state"
    MAINTENANCE_PREDICTIONS = "maintenance_predictions"
    SAFETY_ASSESSMENT = "safety_assessment"
    EXECUTIVE_REPORT = "executive_report"

    # Approval
    APPROVAL_REQUESTS = "approval_requests"
    PENDING_APPROVALS = "pending_approvals"

    # Workflow control
    WORKFLOW_STATUS = "workflow_status"
    ERRORS = "workflow_errors"
    WARNINGS = "workflow_warnings"

    # User info
    USER_ID = "user_id"
    USER_ROLE = "user_role"
