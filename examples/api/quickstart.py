"""AeroTwin AI — API Quickstart Examples.

Run with: python examples/api/quickstart.py

Prerequisites: AeroTwin API running at http://localhost:8000
"""

import requests

BASE_URL = "http://localhost:8000/api/v1"


def login():
    """Authenticate and get JWT tokens."""
    resp = requests.post(f"{BASE_URL}/auth/login", json={
        "email": "admin@aerotwin.ai",
        "password": "admin123",
    })
    resp.raise_for_status()
    data = resp.json()
    print(f"✓ Logged in as: {data['user']['name']} ({data['user']['role']})")
    return data["access_token"]


def list_towers(token: str):
    """List all wind turbines."""
    resp = requests.get(f"{BASE_URL}/towers", headers={
        "Authorization": f"Bearer {token}",
    })
    resp.raise_for_status()
    data = resp.json()
    print(f"✓ Found {data['pagination']['total_items']} towers")
    return data["data"]


def get_tower_health(token: str, tower_id: str):
    """Get detailed tower information including health."""
    resp = requests.get(f"{BASE_URL}/towers/{tower_id}", headers={
        "Authorization": f"Bearer {token}",
    })
    resp.raise_for_status()
    tower = resp.json()
    print(f"✓ Tower {tower['name']}: health={tower['health_score']}, "
          f"status={tower['status']}, defects={tower.get('defect_count', 0)}")
    return tower


def get_prediction(token: str, tower_id: str):
    """Get RUL forecast for a tower."""
    resp = requests.get(f"{BASE_URL}/predictions/remaining-life/{tower_id}",
        headers={"Authorization": f"Bearer {token}"},
        params={"horizon_days": 90},
    )
    resp.raise_for_status()
    pred = resp.json()
    print(f"✓ RUL: {pred['remaining_useful_life_days']} days "
          f"[{pred['confidence_interval'][0]}, {pred['confidence_interval'][1]}]")
    return pred


def get_digital_twin(token: str, tower_id: str):
    """Get current digital twin state."""
    resp = requests.get(f"{BASE_URL}/digital-twins/{tower_id}", headers={
        "Authorization": f"Bearer {token}",
    })
    resp.raise_for_status()
    twin = resp.json()
    print(f"✓ Digital Twin v{twin['version']}: status={twin['status']}, "
          f"defects={len(twin.get('defects', []))}")
    return twin


def check_health():
    """Check system health."""
    resp = requests.get(f"{BASE_URL}/health")
    resp.raise_for_status()
    health = resp.json()
    print(f"✓ System: {health['status']} "
          f"(DB: {health['components']['database']['status']}, "
          f"Redis: {health['components']['redis']['status']})")
    return health


def main():
    print("=" * 60)
    print("AeroTwin AI — API Quickstart")
    print("=" * 60)
    print()

    # 1. Health check
    check_health()
    print()

    # 2. Login
    token = login()
    print()

    # 3. List towers
    towers = list_towers(token)
    if not towers:
        print("No towers found. Run seed_data.py first.")
        return
    print()

    # 4. Get first tower's details
    tower = get_tower_health(token, towers[0]["id"])
    print()

    # 5. Get prediction
    pred = get_prediction(token, towers[0]["id"])
    print()

    # 6. Get digital twin
    twin = get_digital_twin(token, towers[0]["id"])
    print()

    print("=" * 60)
    print("✓ All API calls successful!")
    print("=" * 60)


if __name__ == "__main__":
    main()
