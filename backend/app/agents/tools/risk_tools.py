"""Risk calculation and safety assessment tools."""


def calculate_risk_score(
    defect_count: int, severity: str, health_score: float,
    weather_risk: float, maintenance_overdue: bool,
) -> dict:
    """Calculate an overall risk score for a tower based on multiple factors.

    Args:
        defect_count: Number of active defects.
        severity: Highest severity level among defects.
        health_score: Tower health score (0-100).
        weather_risk: Weather deterioration factor (0.0-1.0).
        maintenance_overdue: Whether maintenance is past due.

    Returns:
        dict with risk score, level, and contributing factors.
    """
    severity_map = {"critical": 40, "high": 25, "medium": 10, "low": 5}
    severity_penalty = severity_map.get(severity, 0)
    health_penalty = max(0, (100 - health_score) * 0.3)
    weather_penalty = weather_risk * 20
    maintenance_penalty = 15 if maintenance_overdue else 0

    total = severity_penalty + health_penalty + weather_penalty + maintenance_penalty
    total = min(100, total)

    if total >= 70:
        level = "critical"
    elif total >= 40:
        level = "high"
    elif total >= 20:
        level = "medium"
    else:
        level = "low"

    return {
        "status": "success",
        "risk_score": round(total, 1),
        "risk_level": level,
        "contributors": {
            "severity_penalty": severity_penalty,
            "health_penalty": round(health_penalty, 1),
            "weather_penalty": round(weather_penalty, 1),
            "maintenance_penalty": maintenance_penalty,
        },
    }


def assess_mission_safety(
    wind_speed_kmh: float, visibility_km: float,
    precipitation_pct: float, tower_height: float,
) -> dict:
    """Assess whether weather conditions are safe for a drone mission.

    Args:
        wind_speed_kmh: Current wind speed in km/h.
        visibility_km: Visibility in kilometers.
        precipitation_pct: Precipitation probability percentage.
        tower_height: Tower height in meters.

    Returns:
        dict with safety verdict and restrictions.
    """
    restrictions = []
    is_safe = True

    if wind_speed_kmh > 30:
        restrictions.append("wind_too_high")
        is_safe = False
    elif wind_speed_kmh > 20:
        restrictions.append("moderate_wind_caution")

    if visibility_km < 3:
        restrictions.append("low_visibility")
        is_safe = False
    elif visibility_km < 5:
        restrictions.append("reduced_visibility_caution")

    if precipitation_pct > 60:
        restrictions.append("high_precipitation_risk")
        is_safe = False
    elif precipitation_pct > 30:
        restrictions.append("moderate_precipitation_caution")

    return {
        "status": "success",
        "is_safe": is_safe,
        "restrictions": restrictions,
        "max_safe_altitude_m": min(400, tower_height + 50) if is_safe else 0,
        "caution_notes": [
            "Maintain visual line of sight at all times.",
            "Check local airspace restrictions before flight.",
        ],
    }
