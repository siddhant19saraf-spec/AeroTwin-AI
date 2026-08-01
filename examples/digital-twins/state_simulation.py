"""AeroTwin AI — Digital Twin State Simulation Example.

Demonstrates how to interact with the Digital Twin Engine for
state synchronization and what-if simulation.

Requires: AeroTwin API running
"""

import asyncio
from datetime import datetime, timedelta

import httpx


async def simulate_twin_workflow():
    """Walk through a complete digital twin interaction cycle."""
    base_url = "http://localhost:8000/api/v1"
    token = await login(base_url)
    headers = {"Authorization": f"Bearer {token}"}

    async with httpx.AsyncClient(base_url=base_url, headers=headers) as client:
        # 1. Get tower list
        resp = await client.get("/towers", params={"page_size": 1})
        tower = resp.json()["data"][0]
        tower_id = tower["id"]
        print(f"1. Selected tower: {tower['name']} ({tower_id})")

        # 2. Get current digital twin state
        resp = await client.get(f"/digital-twins/{tower_id}")
        twin = resp.json()
        print(f"2. Digital Twin v{twin['version']}: {twin['status']}")
        print(f"   Telemetry: wind={twin['telemetry']['wind_speed']}m/s, "
              f"power={twin['telemetry']['power_output']}MW")

        # 3. Run a what-if simulation
        resp = await client.post(
            f"/digital-twins/{tower_id}/simulate",
            json={
                "wind_speed": 35.0,  # Storm conditions
                "wind_direction": 180,
                "turbulence_intensity": 0.25,
            },
        )
        sim = resp.json()
        print(f"3. Storm simulation complete (ID: {sim['simulation_id']})")
        print(f"   Max stress: {sim['stress_profile']['max_stress_mpa']}MPa "
              f"(safety: {sim['stress_profile']['safety_factor']})")
        print(f"   Defect probability increase: {sim['predicted_defect_probability']:.0%}")

        # 4. Check for anomalies
        resp = await client.get(
            f"/predictions/anomalies/{tower_id}",
            params={"lookback_hours": 24},
        )
        anomalies = resp.json()
        if anomalies["anomalies"]:
            print(f"4. {len(anomalies['anomalies'])} anomalies detected:")
            for a in anomalies["anomalies"]:
                print(f"   - {a['metric']}: {a['value']} "
                      f"(expected: {a['expected_range']}, severity: {a['severity']})")
        else:
            print("4. No anomalies detected (all clear)")

        # 5. Get updated health forecast
        resp = await client.get(
            f"/predictions/remaining-life/{tower_id}",
            params={"horizon_days": 90},
        )
        pred = resp.json()
        print(f"5. Updated RUL: {pred['remaining_useful_life_days']} days "
              f"[{pred['confidence_interval'][0]}, {pred['confidence_interval'][1]}]")
        print(f"   Health score: {pred['health_score']:.2f}")

        print("\n✓ Digital twin workflow complete!")


async def login(base_url: str) -> str:
    """Authenticate and return access token."""
    async with httpx.AsyncClient(base_url=base_url) as client:
        resp = await client.post("/auth/login", json={
            "email": "admin@aerotwin.ai",
            "password": "admin123",
        })
        return resp.json()["access_token"]


if __name__ == "__main__":
    asyncio.run(simulate_twin_workflow())
