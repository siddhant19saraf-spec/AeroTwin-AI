"""Executive copilot analyzer — deterministic natural-language Q&A.

Produces CopilotResponse-compatible dicts from dashboard context without
requiring an LLM. Used as the fallback when the ADK copilot agent cannot
be reached, and as the primary answer engine in tests.
"""

from __future__ import annotations

from typing import Any

QUESTION_ROUTES = {
    "risk": ("risk", "critical", "threat", "exposure", "mitigat"),
    "maintenance": ("maintenance", "backlog", "repair", "component", "rul"),
    "mission": ("mission", "success", "flight", "operations"),
    "cost": ("cost", "budget", "spend", "optimiz", "efficien"),
    "health": ("health", "fleet health", "condition", "score"),
    "compliance": ("compliance", "regulat", "violation", "audit"),
}


def analyze_executive_question(question: str, context: dict[str, Any]) -> dict:
    """Analyze a natural-language question against executive context.

    Args:
        question: The user's question text.
        context: build_copilot_context output (dashboard/analytics/ranking/risk).

    Returns:
        dict with summary, key_findings, business_risks,
        maintenance_priorities, cost_optimizations, recommended_actions.
    """
    dashboard = context.get("dashboard") or {}
    fleet = dashboard.get("fleet") or {}
    kpis = {k.get("key"): k for k in (dashboard.get("kpis") or [])}
    insights = dashboard.get("insights") or []
    ranking = context.get("ranking") or []

    fleet_health = fleet.get("avg_health_score")
    critical = int(fleet.get("critical", 0) or 0)
    open_defects = int(fleet.get("open_defects", 0) or 0)
    active = fleet.get("active_towers", 0)
    mission_success = (kpis.get("mission_success") or {}).get("value")
    risk_score = fleet.get("risk_score")

    lowered = question.lower()
    route = _route_question(lowered)

    key_findings = [
        f"Fleet health is {fleet_health}% across {active} active assets."
    ]
    if open_defects:
        key_findings.append(f"{open_defects} open defect(s) are tracked fleet-wide.")
    if mission_success is not None:
        key_findings.append(f"Mission success rate is {mission_success}%.")

    risks = []
    if critical:
        risks.append(f"{critical} asset(s) flagged critical and require immediate attention.")
    if open_defects:
        risks.append(f"{open_defects} open defect(s) remain unresolved.")
    if not risks:
        risks.append("No critical assets currently flagged.")

    priorities = [
        i.get("message") for i in insights if i.get("type") == "action"
    ] or ["No urgent maintenance actions at this time."]

    cost_optimizations = [
        "Repair critical defects first to prevent failure-driven emergency premiums."
    ]
    if fleet_health is not None and fleet_health < 70:
        cost_optimizations.append(
            "Fleet health below 70%: prioritize preventive maintenance to avoid "
            "failure-driven replacement costs."
        )

    recommended_actions = [
        "Continue scheduled inspection cadence for all active assets.",
        "Monitor degraded assets until health recovers above 60.",
    ]

    worst = _worst_asset(ranking)
    if worst:
        recommended_actions.append(
            f"Schedule corrective maintenance for '{worst.get('tower_name') or worst.get('tower_id')}' "
            f"(health {worst.get('health_score')}%, risk {worst.get('risk_level')})."
        )

    if route == "risk":
        summary = (
            f"Risk assessment: {len(risks)} key risk(s) identified; "
            f"average fleet risk score {risk_score}."
        )
    elif route == "maintenance":
        summary = (
            f"Maintenance overview: {len(priorities)} prioritized action(s) "
            f"from the current backlog."
        )
    elif route == "mission":
        summary = (
            f"Mission performance: success rate {mission_success}% across "
            f"{fleet.get('total_missions', 0)} missions."
        )
    elif route == "cost":
        summary = (
            "Cost optimization: focus spend on critical defects and preventive "
            "maintenance to avoid emergency repair premiums."
        )
    elif route == "health":
        summary = (
            f"Fleet health: average {fleet_health}%. "
            f"{critical} critical, "
            f"{fleet.get('degraded', 0) or 0} degraded asset(s)."
        )
    elif route == "compliance":
        summary = _compliance_summary(insights, open_defects)
    else:
        posture = "healthy" if (fleet_health or 0) >= 75 else "watchful"
        summary = (
            f"Executive summary: fleet health {fleet_health}%, {critical} critical "
            f"asset(s), {open_defects} open defect(s). Overall posture is {posture}."
        )

    return {
        "summary": summary,
        "key_findings": key_findings,
        "business_risks": risks,
        "maintenance_priorities": priorities,
        "cost_optimizations": cost_optimizations,
        "recommended_actions": recommended_actions,
    }


def _route_question(question: str) -> str | None:
    """Pick the closest intent route by keyword scoring."""
    best_route: str | None = None
    best_score = 0
    for route, keywords in QUESTION_ROUTES.items():
        score = sum(1 for kw in keywords if kw in question)
        if score > best_score:
            best_score = score
            best_route = route
    return best_route if best_score else None


def _worst_asset(ranking: list[dict]) -> dict | None:
    """Return the lowest-health asset from the ranking, if any."""
    scored = [r for r in ranking if r.get("health_score") is not None]
    if not scored:
        return None
    return min(scored, key=lambda r: r["health_score"])


def _compliance_summary(insights: list[dict], open_defects: int) -> str:
    violations = [
        i.get("message") for i in insights
        if i.get("type") == "warning" and i.get("severity") in ("critical", "high")
    ]
    if violations:
        return (
            f"Compliance: {len(violations)} policy area(s) require attention "
            f"with {open_defects} open defect(s)."
        )
    return f"Compliance: no open violations; {open_defects} open defect(s) within tolerance."
