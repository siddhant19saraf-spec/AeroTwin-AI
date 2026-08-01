"""API v1 Router Aggregator â€” registers all route modules."""

from fastapi import APIRouter

from app.agents import agent_router as adk_agent_router
from app.api.v1 import (
    admin,
    auth,
    defects,
    digital_twins,
    health,
    inspections,
    maintenance,
    missions,
    notifications,
    reports,
    towers,
    users,
)
from app.api.v1.auth_admin import router as auth_admin_router
from app.api.v1.camera import router as camera_router
from app.api.v1.drones import router as drones_router
from app.audit.api import router as audit_router
from app.executive.api import router as executive_router
from app.metrics.api import router as metrics_router
from app.mlops.api import router as mlops_router
from app.ops.api import router as ops_router
from app.orchestration.api import router as orchestration_router
from app.predict.api import router as predict_router
from app.realtime.api import router as realtime_router
from app.twin.api import router as twin_router
from app.vision.api import router as vision_router

api_v1_router = APIRouter()

api_v1_router.include_router(health.router, prefix="/health", tags=["Health"])
api_v1_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_v1_router.include_router(users.router, prefix="/users", tags=["Users"])
api_v1_router.include_router(towers.router, prefix="/towers", tags=["Towers"])
api_v1_router.include_router(missions.router, prefix="/missions", tags=["Missions"])
api_v1_router.include_router(inspections.router, prefix="/inspections", tags=["Inspections"])
api_v1_router.include_router(defects.router, prefix="/defects", tags=["Defects"])
api_v1_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
api_v1_router.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
api_v1_router.include_router(digital_twins.router, prefix="/digital-twins", tags=["Digital Twins"])
api_v1_router.include_router(maintenance.router, prefix="/maintenance", tags=["Maintenance"])
api_v1_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
api_v1_router.include_router(auth_admin_router, prefix="/auth/admin", tags=["Authentication Admin"])
api_v1_router.include_router(drones_router, prefix="/drones", tags=["Drones"])
api_v1_router.include_router(adk_agent_router, prefix="/agent", tags=["AI Agents"])
api_v1_router.include_router(vision_router, prefix="/vision", tags=["Vision Inspection Engine"])
api_v1_router.include_router(twin_router, prefix="/twins", tags=["Digital Twin Engine"])
api_v1_router.include_router(predict_router, prefix="/predict", tags=["Predictive Maintenance"])
api_v1_router.include_router(orchestration_router, prefix="/orchestration", tags=["Workflow Orchestration"])
api_v1_router.include_router(metrics_router, prefix="/metrics", tags=["Metrics"])
api_v1_router.include_router(camera_router, prefix="/camera", tags=["Camera & Media"])
api_v1_router.include_router(audit_router, prefix="/audit", tags=["Audit"])
api_v1_router.include_router(executive_router, prefix="/executive", tags=["Executive Intelligence"])
api_v1_router.include_router(mlops_router, tags=["MLOps"])
api_v1_router.include_router(ops_router, tags=["Ops"])
# Realtime router declares relative /realtime/* paths (WS + SSE + broadcast).
api_v1_router.include_router(realtime_router, tags=["Real-time"])
