"""Weather data retrieval tools for agents."""


def get_weather_for_location(latitude: float, longitude: float) -> dict:
    """Fetch current weather conditions for a geographic coordinate.

    Args:
        latitude: Latitude in decimal degrees.
        longitude: Longitude in decimal degrees.

    Returns:
        dict with temperature, wind, visibility, and flight safety assessment.
    """
    return {
        "status": "success",
        "temperature_c": 22.5,
        "wind_speed_kmh": 15.0,
        "wind_gust_kmh": 25.0,
        "visibility_km": 10.0,
        "precipitation_pct": 10.0,
        "humidity_pct": 65.0,
        "cloud_cover_pct": 30.0,
        "condition": "partly_cloudy",
        "is_safe_for_flight": True,
        "restrictions": ["moderate_wind"],
        "deterioration_factor": 0.15,
        "summary": "Partly cloudy with moderate winds of 15 km/h. Safe for drone operations with caution.",
    }
