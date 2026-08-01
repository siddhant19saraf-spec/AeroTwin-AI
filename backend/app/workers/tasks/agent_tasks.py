"""
AeroTwin AI — Agent Execution Celery Tasks

Background tasks for running ADK-based AI agent workflows. Supports
sequential pipelines, single-agent execution, and parallel agent
execution using Celery groups for concurrency.

Tasks:
- task_run_agent_pipeline: Run a full sequential workflow of agents
- task_run_agent_single: Execute a single agent with given input
- task_run_agent_parallel: Execute multiple agents in parallel
"""

import asyncio
import time
from typing import Any

import structlog

from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
    queue="agents",
)
def task_run_agent_pipeline(
    self,
    workflow_id: str,
    tower_id: str,
    inspection_request: dict[str, Any] | None = None,
) -> dict:
    """Run the full ADK agent sequential pipeline.

    Executes agents in sequence: planner -> inspector -> analyst ->
    reporter -> notifier. Each agent receives the output of the previous
    as context.

    Args:
        workflow_id: Unique workflow identifier for tracing.
        tower_id: The tower context for agent decisions.
        inspection_request: Initial inspection request data.

    Returns:
        Dict with all agent outputs, final decision, and trace metadata.
    """
    t0 = time.monotonic()
    logger.info(
        "Agent pipeline started",
        workflow_id=workflow_id,
        tower_id=tower_id,
    )

    pipeline_results = {
        "workflow_id": workflow_id,
        "tower_id": tower_id,
        "agents": [],
        "status": "running",
    }

    try:
        async def _run_planner() -> dict:
            from app.orchestration.agents.planner import PlannerAgent

            agent = PlannerAgent()
            result = await agent.plan(
                tower_id=tower_id,
                request=inspection_request or {},
                workflow_id=workflow_id,
            )
            return {"agent": "planner", **result}

        async def _run_inspector(context: dict) -> dict:
            from app.orchestration.agents.inspector import InspectorAgent

            agent = InspectorAgent()
            result = await agent.inspect(
                tower_id=tower_id,
                plan=context,
                workflow_id=workflow_id,
            )
            return {"agent": "inspector", **result}

        async def _run_analyst(context: dict) -> dict:
            from app.orchestration.agents.analyst import AnalystAgent

            agent = AnalystAgent()
            result = await agent.analyze(
                tower_id=tower_id,
                inspection_data=context,
                workflow_id=workflow_id,
            )
            return {"agent": "analyst", **result}

        async def _run_reporter(context: dict) -> dict:
            from app.orchestration.agents.reporter import ReporterAgent

            agent = ReporterAgent()
            result = await agent.report(
                tower_id=tower_id,
                analysis=context,
                workflow_id=workflow_id,
            )
            return {"agent": "reporter", **result}

        async def _run_notifier(context: dict) -> dict:
            from app.orchestration.agents.notifier import NotifierAgent

            agent = NotifierAgent()
            result = await agent.notify(
                tower_id=tower_id,
                report=context,
                workflow_id=workflow_id,
            )
            return {"agent": "notifier", **result}

        planner_result = asyncio.run(_run_planner())
        pipeline_results["agents"].append(planner_result)
        logger.info("Planner agent completed", workflow_id=workflow_id)

        inspector_result = asyncio.run(_run_inspector(planner_result))
        pipeline_results["agents"].append(inspector_result)
        logger.info("Inspector agent completed", workflow_id=workflow_id)

        analyst_result = asyncio.run(_run_analyst(inspector_result))
        pipeline_results["agents"].append(analyst_result)
        logger.info("Analyst agent completed", workflow_id=workflow_id)

        reporter_result = asyncio.run(_run_reporter(analyst_result))
        pipeline_results["agents"].append(reporter_result)
        logger.info("Reporter agent completed", workflow_id=workflow_id)

        notifier_result = asyncio.run(_run_notifier(reporter_result))
        pipeline_results["agents"].append(notifier_result)
        logger.info("Notifier agent completed", workflow_id=workflow_id)

        pipeline_results["status"] = "completed"
        pipeline_results["total_elapsed_seconds"] = round(time.monotonic() - t0, 2)
        pipeline_results["final_output"] = notifier_result

        logger.info(
            "Agent pipeline completed",
            workflow_id=workflow_id,
            total_elapsed_seconds=round(time.monotonic() - t0, 2),
        )

        return pipeline_results

    except Exception as exc:
        pipeline_results["status"] = "failed"
        pipeline_results["error"] = str(exc)
        pipeline_results["total_elapsed_seconds"] = round(time.monotonic() - t0, 2)

        logger.exception("Agent pipeline failed", workflow_id=workflow_id)
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    queue="agents",
)
def task_run_agent_single(
    self,
    agent_role: str,
    input_data: dict[str, Any] | None = None,
    workflow_id: str | None = None,
) -> dict:
    """Execute a single agent with the given input.

    Args:
        agent_role: The role/type of agent to run (planner, inspector,
                    analyst, reporter, notifier).
        input_data: Input context data for the agent.
        workflow_id: Optional workflow identifier for tracing.

    Returns:
        Dict with the agent's output, decision, and metadata.
    """
    t0 = time.monotonic()
    logger.info("Running single agent", agent_role=agent_role, workflow_id=workflow_id)

    agent_map = {
        "planner": "app.orchestration.agents.planner.PlannerAgent",
        "inspector": "app.orchestration.agents.inspector.InspectorAgent",
        "analyst": "app.orchestration.agents.analyst.AnalystAgent",
        "reporter": "app.orchestration.agents.reporter.ReporterAgent",
        "notifier": "app.orchestration.agents.notifier.NotifierAgent",
    }

    try:
        import importlib

        module_path, class_name = agent_map[agent_role].rsplit(".", 1)
        module = importlib.import_module(module_path)
        agent_class = getattr(module, class_name)
        agent = agent_class()

        async def _run() -> dict:
            if agent_role == "planner":
                result = await agent.plan(**(input_data or {}))
            elif agent_role == "inspector":
                result = await agent.inspect(**(input_data or {}))
            elif agent_role == "analyst":
                result = await agent.analyze(**(input_data or {}))
            elif agent_role == "reporter":
                result = await agent.report(**(input_data or {}))
            elif agent_role == "notifier":
                result = await agent.notify(**(input_data or {}))
            else:
                raise ValueError(f"Unknown agent role: {agent_role}")

            if isinstance(result, dict):
                return result
            return {"output": str(result)}

        result = asyncio.run(_run())
        elapsed = time.monotonic() - t0

        logger.info(
            "Single agent completed",
            agent_role=agent_role,
            elapsed_seconds=round(elapsed, 2),
        )

        return {
            "agent_role": agent_role,
            "workflow_id": workflow_id,
            "output": result,
            "elapsed_seconds": round(elapsed, 2),
            "status": "completed",
        }

    except KeyError:
        error_msg = f"Unknown agent role: {agent_role}. Valid roles: {list(agent_map.keys())}"
        logger.error(error_msg)
        return {
            "agent_role": agent_role,
            "workflow_id": workflow_id,
            "error": error_msg,
            "status": "failed",
        }

    except Exception as exc:
        logger.exception("Single agent failed", agent_role=agent_role)
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    queue="agents",
)
def task_run_agent_parallel(
    self,
    agent_roles: list[str],
    input_data: dict[str, Any] | None = None,
    workflow_id: str | None = None,
) -> list[dict]:
    """Execute multiple agents in parallel using Celery groups.

    Each agent runs as an independent Celery task in a group, allowing
    concurrent execution across workers.

    Args:
        agent_roles: List of agent roles to run in parallel.
        input_data: Shared input context for all agents.
        workflow_id: Optional workflow identifier for tracing.

    Returns:
        List of result dicts from each agent execution.
    """
    t0 = time.monotonic()
    logger.info("Running parallel agents", roles=agent_roles, workflow_id=workflow_id)

    try:
        from celery import group

        tasks = [
            task_run_agent_single.s(
                agent_role=role,
                input_data=input_data,
                workflow_id=workflow_id,
            )
            for role in agent_roles
        ]

        job = group(tasks)
        result = job.apply_async()

        results = result.get(timeout=600, disable_sync_subtasks=False)
        elapsed = time.monotonic() - t0

        logger.info(
            "Parallel agents completed",
            count=len(agent_roles),
            elapsed_seconds=round(elapsed, 2),
        )

        return list(results) if results else []

    except Exception as exc:
        logger.exception("Parallel agent execution failed")
        raise self.retry(exc=exc)
