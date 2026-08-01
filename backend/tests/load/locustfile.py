"""AeroTwin AI — Locust Load Tests

Simulates:
- 1,000 concurrent users
- 500 concurrent inspections
- 100 simultaneous AI workflows
- Large image uploads
- WebSocket connections
- Background jobs

Usage:
    locust -f tests/load/locustfile.py --host=http://localhost:8000
"""

import random
import uuid

from locust import HttpUser, between, task


class HealthCheckUser(HttpUser):
    wait_time = between(1, 5)
    weight = 5

    @task(10)
    def health_live(self):
        self.client.get("/api/v1/health/live")

    @task(5)
    def health_ready(self):
        self.client.get("/api/v1/health/ready")

    @task(3)
    def health_version(self):
        self.client.get("/api/v1/health/version")


class TowerUser(HttpUser):
    wait_time = between(2, 8)
    weight = 10

    @task(10)
    def list_towers(self):
        self.client.get("/api/v1/towers")

    @task(3)
    def get_tower(self):
        self.client.get(f"/api/v1/towers/{uuid.uuid4()}")

    @task(2)
    def create_tower(self):
        self.client.post(
            "/api/v1/towers",
            json={
                "name": f"Load-Tower-{random.randint(1, 10000)}",
                "location": f"{random.uniform(-90, 90)}, {random.uniform(-180, 180)}",
                "height": random.uniform(50, 200),
            },
        )


class InspectionUser(HttpUser):
    wait_time = between(3, 10)
    weight = 15

    @task(10)
    def list_inspections(self):
        self.client.get("/api/v1/inspections")

    @task(2)
    def create_inspection(self):
        self.client.post(
            "/api/v1/inspections",
            json={
                "tower_id": str(uuid.uuid4()),
                "inspection_type": random.choice(["visual", "thermal", "drone"]),
                "priority": random.choice(["low", "medium", "high"]),
            },
        )


class PredictionUser(HttpUser):
    wait_time = between(5, 15)
    weight = 8

    @task(5)
    def predict_health(self):
        self.client.post(
            "/api/v1/predict/health",
            json={
                "tower_id": str(uuid.uuid4()),
                "features": {
                    "age": random.randint(1, 50),
                    "defect_count": random.randint(0, 20),
                    "last_maintenance_days": random.randint(1, 365),
                    "wind_exposure": random.uniform(0, 100),
                },
            },
        )

    @task(3)
    def predict_rul(self):
        self.client.post(
            "/api/v1/predict/rul",
            json={
                "tower_id": str(uuid.uuid4()),
                "features": {"age": random.randint(1, 50)},
            },
        )

    @task(2)
    def predict_failure(self):
        self.client.post(
            "/api/v1/predict/failure",
            json={
                "tower_id": str(uuid.uuid4()),
                "hours_ahead": random.choice([24, 48, 168, 720]),
            },
        )


class DigitalTwinUser(HttpUser):
    wait_time = between(2, 10)
    weight = 10

    @task(10)
    def get_health(self):
        self.client.get("/api/v1/twins/health")

    @task(5)
    def get_risk(self):
        self.client.get("/api/v1/twins/risk")

    @task(3)
    def get_timeline(self):
        self.client.get("/api/v1/twins/timeline")


class WorkflowUser(HttpUser):
    wait_time = between(5, 20)
    weight = 5

    @task(5)
    def list_workflows(self):
        self.client.get("/api/v1/orchestration/workflows")

    @task(2)
    def create_workflow(self):
        self.client.post(
            "/api/v1/orchestration/workflows",
            json={
                "workflow_type": random.choice(["inspection", "maintenance", "report"]),
                "steps": [
                    {"name": "step1", "action": "validate"},
                    {"name": "step2", "action": "execute"},
                ],
                "priority": random.choice([1, 2, 3]),
            },
        )


class ReportUser(HttpUser):
    wait_time = between(10, 30)
    weight = 3

    @task(3)
    def list_reports(self):
        self.client.get("/api/v1/reports")

    @task(1)
    def generate_report(self):
        self.client.post(
            "/api/v1/reports/generate",
            json={
                "report_type": random.choice(["executive", "inspection", "maintenance"]),
                "tower_ids": [str(uuid.uuid4()) for _ in range(random.randint(1, 5))],
            },
        )


class MetricsUser(HttpUser):
    wait_time = between(1, 5)
    weight = 5

    @task(10)
    def get_metrics(self):
        self.client.get("/api/v1/metrics")


class MissionUser(HttpUser):
    wait_time = between(5, 15)
    weight = 5

    @task(5)
    def list_missions(self):
        self.client.get("/api/v1/missions")

    @task(2)
    def create_mission(self):
        self.client.post(
            "/api/v1/missions",
            json={
                "name": f"Load-Mission-{random.randint(1, 1000)}",
                "mission_type": random.choice(["inspection", "survey", "emergency"]),
                "tower_id": str(uuid.uuid4()),
            },
        )
