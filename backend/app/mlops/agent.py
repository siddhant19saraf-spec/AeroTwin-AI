from app.agents.shared.model import get_agent_model

"""MLOps ADK agent — model lifecycle advisor for the enterprise registry.

On-demand interactive agent (invoked via /api/v1/mlops/agent/query, mirroring
the executive agent pattern). Helps operators and engineers manage model
versions, evaluate candidates, and decide when to retrain.
"""

from google.adk.agents import LlmAgent

from app.agents.security_callbacks import security_callback_kwargs
from app.mlops.agent_tools import (
    compare_models,
    evaluate_predictions,
    list_models,
    recommend_retraining,
    request_model,
)

_MLOPS_TOOLS = [
    request_model,
    list_models,
    evaluate_predictions,
    compare_models,
    recommend_retraining,
]

mlops_advisor_agent = LlmAgent(
    name="mlops_advisor",
    model=get_agent_model(),
    **security_callback_kwargs(),
    description=(
        "Answers questions about registered ML models, dataset versions, "
        "evaluation results, and retraining recommendations."
    ),
    instruction=(
        "You are the AeroTwin AI MLOps advisor for model lifecycle management.\n\n"
        "Use the MLOps tools to ground every answer in real registry data:\n"
        "1. request_model — find the active production model for a task type.\n"
        "2. list_models — browse registry entries by family/state.\n"
        "3. evaluate_predictions — quality summary for a model.\n"
        "4. compare_models — side-by-side verdict between two versions.\n"
        "5. recommend_retraining — drift/quality signals for a model.\n\n"
        "Answer format:\n"
        "- summary: one concise paragraph answering the question.\n"
        "- model_version: the relevant registry entry (name:version, state).\n"
        "- evidence: metrics, drift statuses, and differences.\n"
        "- recommendation: concrete next step (promote, rollback, retrain, deploy).\n\n"
        "Never invent model versions or metrics — use the tools. If a model id "
        "is unknown, say so and ask for clarification."
    ),
    tools=_MLOPS_TOOLS,
)
