"""
AeroTwin AI — Retry Manager

Manages task and workflow retry logic with configurable strategies,
exponential backoff, and maximum retry limits. Works with the state
machine to transition workflows back to running state.
"""

from datetime import datetime

import structlog

from app.orchestration.models.enums import RetryStrategy
from app.orchestration.models.schemas import WorkflowInstance

logger = structlog.get_logger(__name__)

BASE_DELAY = 30.0
MAX_DELAY = 300.0


class RetryManager:
    """Manages retry logic with configurable backoff strategies."""

    def should_retry(self, workflow: WorkflowInstance) -> bool:
        """Check if the workflow has retries remaining."""
        return workflow.retry_count < workflow.config.max_retries

    def get_retry_delay(self, workflow: WorkflowInstance) -> float:
        """Calculate delay in seconds based on the configured retry strategy."""
        strategy = workflow.config.retry_strategy
        retry_count = workflow.retry_count

        if strategy == RetryStrategy.FIXED:
            return BASE_DELAY
        elif strategy == RetryStrategy.EXPONENTIAL_BACKOFF:
            delay = BASE_DELAY * (2 ** retry_count)
            return min(delay, MAX_DELAY)
        elif strategy == RetryStrategy.LINEAR_BACKOFF:
            return BASE_DELAY * (retry_count + 1)
        elif strategy == RetryStrategy.IMMEDIATE:
            return 0.0
        else:
            return BASE_DELAY

    def record_retry(self, workflow: WorkflowInstance) -> WorkflowInstance:
        """Increment retry count, update status, and return updated workflow."""
        workflow.retry_count += 1
        workflow.updated_at = datetime.utcnow()
        logger.info(
            "Retry recorded for workflow",
            workflow_id=workflow.id,
            retry_count=workflow.retry_count,
            max_retries=workflow.config.max_retries,
        )
        return workflow

    def reset_retries(self, workflow: WorkflowInstance) -> WorkflowInstance:
        """Reset retry count to zero."""
        workflow.retry_count = 0
        workflow.updated_at = datetime.utcnow()
        logger.debug("Retries reset for workflow", workflow_id=workflow.id)
        return workflow


_retry_manager_instance: RetryManager | None = None


def get_retry_manager() -> RetryManager:
    """Return the singleton RetryManager instance."""
    global _retry_manager_instance
    if _retry_manager_instance is None:
        _retry_manager_instance = RetryManager()
    return _retry_manager_instance
