"use client";

import { Navigation, Play, ListTodo } from "lucide-react";
import * as React from "react";

import { CameraPreview } from "@/components/mission-planner/camera-preview";
import { DroneConnectionPanel } from "@/components/mission-planner/drone-connection";
import { FlightHUD } from "@/components/mission-planner/flight-hud";
import { MissionControls } from "@/components/mission-planner/mission-controls";
import { MissionMap } from "@/components/mission-planner/mission-map";
import { PreFlightChecklist } from "@/components/mission-planner/pre-flight-checklist";
import { TelemetryPanel } from "@/components/mission-planner/telemetry-panel";
import { WaypointEditor } from "@/components/mission-planner/waypoint-editor";
import { useDrone } from "@/hooks/use-drone";
import { useTelemetry } from "@/hooks/use-telemetry";
import { cn } from "@/lib/utils";
import { droneService } from "@/services/drone-service";
import type { Waypoint, CameraCaptureResult, MissionPlan } from "@/types/drone";

export default function MissionPlannerPage() {
  const { info, connected, connecting, actionLoading, connect, disconnect, sendAction, runPreFlightCheck, preFlightResult } = useDrone();
  const { telemetry, connected: wsConnected } = useTelemetry("default", connected);

  const [waypoints, setWaypoints] = React.useState<Waypoint[]>([
    { latitude: 40.7128, longitude: -74.006, altitude_m: 50, speed_m_s: 5, heading_deg: 0, hover_time_s: 0, camera_trigger: true, inspection_zone: "", acceptance_radius_m: 2 },
    { latitude: 40.7160, longitude: -74.002, altitude_m: 55, speed_m_s: 5, heading_deg: 45, hover_time_s: 2, camera_trigger: true, inspection_zone: "", acceptance_radius_m: 2 },
    { latitude: 40.7200, longitude: -73.998, altitude_m: 60, speed_m_s: 4, heading_deg: 90, hover_time_s: 1, camera_trigger: true, inspection_zone: "", acceptance_radius_m: 2 },
    { latitude: 40.7180, longitude: -74.004, altitude_m: 45, speed_m_s: 6, heading_deg: 180, hover_time_s: 0, camera_trigger: false, inspection_zone: "", acceptance_radius_m: 2 },
    { latitude: 40.7130, longitude: -74.008, altitude_m: 50, speed_m_s: 5, heading_deg: 270, hover_time_s: 3, camera_trigger: true, inspection_zone: "", acceptance_radius_m: 2 },
  ]);

  const [selectedWaypoint, setSelectedWaypoint] = React.useState<number | null>(null);
  const [missionState, setMissionState] = React.useState("");
  const [images, setImages] = React.useState<CameraCaptureResult[]>([]);
  const [capturing, setCapturing] = React.useState(false);
  const [preFlightRunning, setPreFlightRunning] = React.useState(false);
  const [missionName, setMissionName] = React.useState("Inspection Mission");
  const [localAction, setLocalAction] = React.useState<string | null>(null);

  const doAction = React.useCallback(async (action: string) => {
    const result = await sendAction(action);
    if (action === "arm") setMissionState("armed");
    else if (action === "takeoff") setMissionState("flying");
    else if (action === "land") setMissionState("landed");
    else if (action === "rtl") setMissionState("returning");
    return result;
  }, [sendAction]);

  const handleUpload = React.useCallback(async () => {
    setLocalAction("upload");
    try {
      const plan: MissionPlan = {
        id: crypto.randomUUID(),
        name: missionName,
        waypoints,
        drone_id: "default",
        return_to_launch: true,
        rtl_altitude_m: 30,
        emergency_landing_enabled: true,
        geofence_radius_m: 500,
        max_altitude_m: 120,
        pre_flight_checks: {},
        tower_id: "",
      };
      const result = await droneService.uploadMission(plan);
      if (result.success) setMissionState("uploaded");
      return result.success;
    } finally {
      setLocalAction(null);
    }
  }, [missionName, waypoints]);

  const handleExecute = React.useCallback(async () => {
    setLocalAction("execute");
    try {
      const plan: MissionPlan = {
        id: crypto.randomUUID(),
        name: missionName,
        waypoints,
        drone_id: "default",
        return_to_launch: true,
        rtl_altitude_m: 30,
        emergency_landing_enabled: true,
        geofence_radius_m: 500,
        max_altitude_m: 120,
        pre_flight_checks: {},
        tower_id: "",
      };
      const result = await droneService.executeMission(plan);
      if (result.success) setMissionState("active");
      return result.success;
    } finally {
      setLocalAction(null);
    }
  }, [missionName, waypoints]);

  const handlePause = React.useCallback(async () => {
    const result = await droneService.pauseMission();
    if (result.success) setMissionState("paused");
    return result;
  }, []);

  const handleResume = React.useCallback(async () => {
    const result = await droneService.resumeMission();
    if (result.success) setMissionState("active");
    return result;
  }, []);

  const handleCancel = React.useCallback(async () => {
    const result = await droneService.cancelMission();
    if (result.success) setMissionState("cancelled");
    return result;
  }, []);

  const handleCapture = React.useCallback(async () => {
    setCapturing(true);
    try {
      const result = await droneService.captureImage();
      setImages((prev) => [result, ...prev]);
    } finally {
      setCapturing(false);
    }
  }, []);

  const handlePreFlight = React.useCallback(async () => {
    setPreFlightRunning(true);
    try {
      await runPreFlightCheck();
    } finally {
      setPreFlightRunning(false);
    }
  }, [runPreFlightCheck]);

  const handleAddWaypoint = React.useCallback((lat: number, lng: number) => {
    setWaypoints((prev) => [...prev, {
      latitude: lat, longitude: lng, altitude_m: 50, speed_m_s: 5,
      heading_deg: 0, hover_time_s: 0, camera_trigger: true,
      inspection_zone: "", acceptance_radius_m: 2,
    }]);
  }, []);

  const latestImage = images[0] || null;

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">Mission Planner</h1>
          <p className="page-subtitle">Plan, upload, and execute autonomous drone inspection missions</p>
        </div>
        <div className="flex items-center gap-2">
          <input
            type="text"
            value={missionName}
            onChange={(e) => setMissionName(e.target.value)}
            className="h-9 rounded-md border border-border/30 bg-muted/30 px-3 text-sm text-foreground outline-none focus:border-primary/50"
          />
          <span className={cn(
            "rounded-full px-2 py-1 text-[10px] font-medium",
            connected ? "bg-success/10 text-success" : "bg-muted text-muted-foreground"
          )}>
            {connected ? "Drone Connected" : "Simulation Mode"}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Waypoints" value={waypoints.length} icon={<ListTodo className="h-4 w-4" />} />
        <KpiCard label="Mission Status" value={missionState || "Ready"} icon={<Navigation className="h-4 w-4" />} color={missionState === "active" ? "text-success" : "text-muted-foreground"} />
        <KpiCard label="Battery" value={info ? `${info.battery.toFixed(0)}%` : "N/A"} icon={null} color={info && info.battery > 20 ? "text-success" : "text-destructive"} />
        <KpiCard label="Captured" value={images.length} icon={<Play className="h-4 w-4" />} />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2 space-y-6">
          <MissionMap
            waypoints={waypoints}
            telemetry={telemetry}
            selectedWaypoint={selectedWaypoint}
            onSelectWaypoint={setSelectedWaypoint}
            onAddWaypoint={handleAddWaypoint}
          />
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            <WaypointEditor waypoints={waypoints} onChange={setWaypoints} />
            <div className="space-y-6">
              <MissionControls
                missionState={missionState}
                onArm={() => doAction("arm")}
                onDisarm={() => doAction("disarm")}
                onTakeoff={() => doAction("takeoff")}
                onLand={() => doAction("land")}
                onRTL={() => doAction("rtl")}
                onPause={handlePause}
                onResume={handleResume}
                onCancel={handleCancel}
                onEmergencyStop={() => doAction("emergency_stop")}
                onUpload={handleUpload}
                onExecute={handleExecute}
                loading={actionLoading || localAction}
                connected={connected}
              />
              <PreFlightChecklist
                result={preFlightResult}
                onRunCheck={handlePreFlight}
                running={preFlightRunning}
              />
            </div>
          </div>
        </div>

        <div className="xl:col-span-1 space-y-6">
          <DroneConnectionPanel
            info={info}
            connected={connected}
            connecting={connecting}
            onConnect={(cs) => connect(cs)}
            onDisconnect={disconnect}
          />
          <FlightHUD telemetry={telemetry} />
          <TelemetryPanel telemetry={telemetry} connected={wsConnected} />
          <CameraPreview
            latestImage={latestImage}
            onCapture={handleCapture}
            capturing={capturing}
            connected={connected}
            images={images}
          />
        </div>
      </div>
    </div>
  );
}

function KpiCard({ label, value, icon, color }: { label: string; value: string | number; icon: React.ReactNode | null; color?: string }) {
  return (
    <div className="rounded-lg border border-border/30 bg-card p-3 shadow-sm">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">{label}</span>
        {icon && <span className="text-muted-foreground">{icon}</span>}
      </div>
      <p className={cn("mt-1 text-xl font-bold", color || "text-foreground")}>{value}</p>
    </div>
  );
}
