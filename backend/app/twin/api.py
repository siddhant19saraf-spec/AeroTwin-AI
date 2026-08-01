"""FastAPI router for the Digital Twin Engine.

Endpoints:
    GET    /twins/search                    - Search twins across towers
    GET    /twins/{tower_id}                - Get current twin state
    POST   /twins/{tower_id}                - Create/update twin state
    POST   /twins/{tower_id}/sync           - Full sync pipeline
    POST   /twins/{tower_id}/sync/from-vision - Sync from vision inspection
    GET    /twins/{tower_id}/health         - Health snapshot
    GET    /twins/{tower_id}/risk           - Risk assessment
    GET    /twins/{tower_id}/timeline       - Event timeline
    GET    /twins/{tower_id}/timeline/inspection - Inspection timeline
    GET    /twins/{tower_id}/versions       - Version history
    GET    /twins/{tower_id}/compare        - Compare two versions
    GET    /twins/{tower_id}/sync-log       - Sync operation logs
    GET    /twins/{tower_id}/trends/health  - Health score trend
    GET    /twins/{tower_id}/trends/risk    - Risk score trend
    GET    /twins/config                    - Twin engine configuration
    WS     /ws/twin/{tower_id}              - Real-time twin updates
"""

from uuid import UUID

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.twin.engine import TwinEngine
from app.twin.models.schemas import (
    HealthSnapshot,
    RiskAssessment,
    SyncFromVisionRequest,
    SyncLogListResponse,
    SyncResult,
    TimelineResponse,
    TwinConfigResponse,
    TwinDiffResponse,
    TwinStateCreate,
    TwinStateResponse,
    TwinWebSocketEvent,
    VersionListResponse,
    VersionSummary,
)
from app.twin.sync.pipeline import SyncInput

router = APIRouter(tags=["Digital Twin Engine"])

# In-memory twin state store (will be DB-backed in production)
_twin_states: dict[str, dict] = {}
_ws_connections: dict[str, set] = {}


def _get_engine() -> TwinEngine:
    return TwinEngine()


def _get_twin_data(tower_id: str) -> dict:
    if tower_id not in _twin_states:
        _twin_states[tower_id] = {
            "tower_id": tower_id,
            "version": 1,
            "snapshot": {
                "status": "active",
                "components": {
                    "structural": {"score": 82.0, "status": "good"},
                    "electrical": {"score": 78.0, "status": "good"},
                    "mechanical": {"score": 91.0, "status": "excellent"},
                    "environmental": {"score": 85.0, "status": "good"},
                    "communication": {"score": 74.0, "status": "fair"},
                },
            },
            "delta": None,
            "health_score": 82.5,
            "component_scores": {"structural": 82.0, "electrical": 78.0, "mechanical": 91.0, "environmental": 85.0, "communication": 74.0},
            "risk_level": "low",
            "risk_score": 18.5,
            "created_by_agent": "system",
            "created_at": "2026-07-26T00:00:00Z",
        }
    return _twin_states[tower_id]


async def _broadcast_ws(tower_id: str, event: TwinWebSocketEvent):
    connections = _ws_connections.get(tower_id, set())
    import json
    from datetime import datetime
    data = event.model_dump(mode="json")
    data["timestamp"] = data["timestamp"].isoformat() if isinstance(data.get("timestamp"), datetime) else data["timestamp"]
    payload = json.dumps(data, default=str)
    stale = set()
    for ws in connections:
        try:
            await ws.send_text(payload)
        except Exception:
            stale.add(ws)
    connections -= stale


@router.get("/search")
async def search_twins(
    query: str = Query("", description="Search by tower name or region"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    """Search digital twins across all towers."""
    results = []
    for tid, state in _twin_states.items():
        if query.lower() in tid.lower() or not query:
            results.append({
                "tower_id": tid,
                "tower_name": f"Tower {tid[:8]}",
                "region": "Unknown",
                "status": state.get("snapshot", {}).get("status", "active"),
                "health_score": state.get("health_score"),
                "health_status": "good",
                "risk_level": state.get("risk_level"),
                "last_inspection": state.get("created_at"),
                "defect_count": 0,
                "twin_version": state.get("version", 0),
            })
    return {"results": results, "total": len(results), "page": page, "size": size}


@router.get("/{tower_id}", response_model=TwinStateResponse)
async def get_twin_state(tower_id: UUID):
    """Get the current digital twin state for a tower."""
    data = _get_twin_data(str(tower_id))
    return TwinStateResponse(
        id=tower_id,
        tower_id=tower_id,
        version=data["version"],
        snapshot=data["snapshot"],
        delta=data.get("delta"),
        health_score=data["health_score"],
        component_scores=data.get("component_scores"),
        risk_level=data.get("risk_level"),
        risk_score=data.get("risk_score"),
        created_by_agent=data.get("created_by_agent"),
        created_at=data.get("created_at", "2026-07-26T00:00:00Z"),
    )


@router.post("/{tower_id}", response_model=TwinStateResponse)
async def create_twin_state(tower_id: UUID, body: TwinStateCreate):
    """Create or update the digital twin state for a tower."""
    tid = str(tower_id)
    existing = _get_twin_data(tid)
    new_version = existing["version"] + 1
    state = {
        "tower_id": tid,
        "version": new_version,
        "snapshot": body.snapshot,
        "delta": body.delta,
        "health_score": body.health_score,
        "component_scores": body.component_scores,
        "risk_level": body.risk_level,
        "risk_score": body.risk_score,
        "created_by_agent": body.created_by_agent or "api",
        "created_at": "2026-07-26T00:00:00Z",
    }
    _twin_states[tid] = state

    await _broadcast_ws(tid, TwinWebSocketEvent(
        event_type="twin_updated",
        tower_id=tower_id,
        data={"version": new_version, "health_score": body.health_score},
    ))

    return TwinStateResponse(
        id=tower_id,
        tower_id=tower_id,
        version=new_version,
        snapshot=body.snapshot,
        delta=body.delta,
        health_score=body.health_score,
        component_scores=body.component_scores,
        risk_level=body.risk_level,
        risk_score=body.risk_score,
        created_by_agent=body.created_by_agent or "api",
        created_at=state["created_at"],
    )


@router.post("/{tower_id}/sync", response_model=SyncResult)
async def sync_twin(tower_id: UUID):
    """Run the full sync pipeline: defects -> health -> risk -> timeline -> snapshot."""
    engine = _get_engine()
    inp = SyncInput(tower_id=tower_id, trigger_event="api_sync", created_by_agent="api")
    result = await engine.sync(inp)

    await _broadcast_ws(str(tower_id), TwinWebSocketEvent(
        event_type="twin_synced",
        tower_id=tower_id,
        data=result.model_dump(mode="json"),
    ))

    return result


@router.post("/{tower_id}/sync/from-vision", response_model=SyncResult)
async def sync_twin_from_vision(tower_id: UUID, body: SyncFromVisionRequest):
    """Sync the digital twin after a vision inspection completes."""
    engine = _get_engine()
    inp = SyncInput(
        tower_id=tower_id,
        active_defects=body.defects,
        trigger_event="vision_inspection_completed",
        created_by_agent=body.created_by_agent,
    )
    result = await engine.sync(inp)

    await _broadcast_ws(str(tower_id), TwinWebSocketEvent(
        event_type="twin_synced_from_vision",
        tower_id=tower_id,
        data={**result.model_dump(mode="json"), "inspection_id": body.inspection_id, "detection_count": body.detection_count},
    ))

    return result


@router.get("/{tower_id}/health", response_model=HealthSnapshot)
async def get_twin_health(tower_id: UUID):
    """Get the current health snapshot for a tower."""
    engine = _get_engine()
    return await engine.get_health(tower_id)


@router.get("/{tower_id}/risk", response_model=RiskAssessment)
async def get_twin_risk(tower_id: UUID):
    """Get the current risk assessment for a tower."""
    engine = _get_engine()
    return await engine.get_risk(tower_id)


@router.get("/{tower_id}/timeline", response_model=TimelineResponse)
async def get_twin_timeline(
    tower_id: UUID,
    event_type: str | None = Query(None, description="Filter by event type"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    """Get the full event timeline for a tower."""
    engine = _get_engine()
    event_types = [event_type] if event_type else None
    return await engine.get_timeline(tower_id, event_types=event_types, page=page, size=size)


@router.get("/{tower_id}/timeline/inspection", response_model=TimelineResponse)
async def get_inspection_timeline(
    tower_id: UUID,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    """Get the inspection-specific timeline for a tower."""
    engine = _get_engine()
    return await engine.get_inspection_timeline(tower_id, page=page, size=size)


@router.get("/{tower_id}/versions", response_model=VersionListResponse)
async def get_twin_versions(
    tower_id: UUID,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    """Get version history for a tower's digital twin."""
    data = _get_twin_data(str(tower_id))
    versions = [
        VersionSummary(
            version=data["version"],
            health_score=data.get("health_score"),
            risk_score=data.get("risk_score"),
            risk_level=data.get("risk_level"),
            created_by_agent=data.get("created_by_agent", "system"),
            created_at=data.get("created_at", "2026-07-26T00:00:00Z"),
            defect_count=0,
        )
    ]
    return VersionListResponse(
        tower_id=tower_id,
        versions=versions,
        total=len(versions),
        page=page,
        size=size,
    )


@router.get("/{tower_id}/compare", response_model=TwinDiffResponse)
async def compare_twin_versions(
    tower_id: UUID,
    from_version: int = Query(..., description="Source version"),
    to_version: int = Query(..., description="Target version"),
):
    """Compare two versions of a tower's digital twin state."""
    data = _get_twin_data(str(tower_id))
    from_snap = data.get("_history", {}).get(str(from_version), data)
    to_snap = data.get("_history", {}).get(str(to_version), data)
    hc = None
    if from_snap.get("health_score") is not None and to_snap.get("health_score") is not None:
        hc = to_snap["health_score"] - from_snap["health_score"]
    rc = None
    if from_snap.get("risk_score") is not None and to_snap.get("risk_score") is not None:
        rc = to_snap["risk_score"] - from_snap["risk_score"]
    return TwinDiffResponse(
        tower_id=tower_id,
        from_version=from_version,
        to_version=to_version,
        health_change=hc,
        risk_change=rc,
        delta=to_snap.get("delta"),
        summary=f"Health: {from_snap.get('health_score', 'N/A')} -> {to_snap.get('health_score', 'N/A')}, Risk: {from_snap.get('risk_level', 'N/A')} -> {to_snap.get('risk_level', 'N/A')}",
    )


@router.get("/{tower_id}/sync-log", response_model=SyncLogListResponse)
async def get_twin_sync_log(
    tower_id: UUID,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    """Get sync operation logs for a tower."""
    return SyncLogListResponse(
        tower_id=tower_id,
        logs=[],
        total=0,
        page=page,
        size=size,
    )


@router.get("/{tower_id}/trends/health")
async def get_health_trend(tower_id: UUID, limit: int = Query(10, ge=1, le=50)):
    """Get health score trend data for a tower."""
    engine = _get_engine()
    return {"tower_id": str(tower_id), "trends": await engine.get_health_trend(tower_id, limit=limit)}


@router.get("/{tower_id}/trends/risk")
async def get_risk_trend(tower_id: UUID, limit: int = Query(10, ge=1, le=50)):
    """Get risk score trend data for a tower."""
    engine = _get_engine()
    return {"tower_id": str(tower_id), "trends": await engine.get_risk_trend(tower_id, limit=limit)}


@router.get("/config", response_model=TwinConfigResponse)
async def get_twin_config():
    """Get the current digital twin engine configuration."""
    from app.twin.config import get_twin_settings
    s = get_twin_settings()
    return TwinConfigResponse(
        health_weights=s.health_weights,
        health_penalties={
            "critical": s.health_penalty_critical,
            "high": s.health_penalty_high,
            "medium": s.health_penalty_medium,
            "low": s.health_penalty_low,
        },
        risk_thresholds={
            "critical": s.risk_threshold_critical,
            "high": s.risk_threshold_high,
            "medium": s.risk_threshold_medium,
            "low": s.risk_threshold_low,
        },
        risk_weights=s.risk_weights,
        sync_enabled=s.sync_enabled,
    )


@router.websocket("/ws/twin/{tower_id}")
async def twin_websocket(ws: WebSocket, tower_id: str):
    """WebSocket for real-time digital twin updates."""
    await ws.accept()
    if tower_id not in _ws_connections:
        _ws_connections[tower_id] = set()
    _ws_connections[tower_id].add(ws)
    try:
        await ws.send_text(f'{{"event_type":"connected","tower_id":"{tower_id}","message":"Connected to twin updates"}}')
        while True:
            data = await ws.receive_text()
            # Client can request a manual sync via WebSocket
            if data == "sync":
                engine = _get_engine()
                inp = SyncInput(tower_id=UUID(tower_id), trigger_event="ws_sync", created_by_agent="ws_client")
                result = await engine.sync(inp)
                import json
                await ws.send_text(json.dumps({"event_type": "sync_completed", "data": result.model_dump(mode="json")}, default=str))
    except WebSocketDisconnect:
        pass
    finally:
        _ws_connections.get(tower_id, set()).discard(ws)
