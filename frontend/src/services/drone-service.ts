import { apiClient } from "@/lib/api-client";
import type { DroneInfo, TelemetryPacket, MissionPlan, MissionStatus, PreFlightCheckResult, CameraCaptureResult, DroneAction } from "@/types/drone";

const BASE = "/drones";

export const droneService = {
  async connect(connectionString = "udp://:14540", droneType = "simulated"): Promise<{ success: boolean; drone: DroneInfo }> {
    const { data } = await apiClient.post(`${BASE}/connect`, { connection_string: connectionString, drone_type: droneType, autopilot: "px4" });
    return data;
  },

  async disconnect(): Promise<{ success: boolean }> {
    const { data } = await apiClient.post(`${BASE}/disconnect`);
    return data;
  },

  async getInfo(): Promise<DroneInfo> {
    const { data } = await apiClient.get(`${BASE}/info`);
    return data;
  },

  async getTelemetry(): Promise<TelemetryPacket> {
    const { data } = await apiClient.get(`${BASE}/telemetry`);
    return data;
  },

  async isConnected(): Promise<{ connected: boolean }> {
    const { data } = await apiClient.get(`${BASE}/connected`);
    return data;
  },

  async sendAction(action: DroneAction): Promise<{ success: boolean }> {
    const { data } = await apiClient.post(`${BASE}/action`, { action, params: {} });
    return data;
  },

  async arm(): Promise<{ success: boolean }> {
    return droneService.sendAction("arm");
  },

  async takeoff(): Promise<{ success: boolean }> {
    return droneService.sendAction("takeoff");
  },

  async land(): Promise<{ success: boolean }> {
    return droneService.sendAction("land");
  },

  async rtl(): Promise<{ success: boolean }> {
    return droneService.sendAction("rtl");
  },

  async hold(): Promise<{ success: boolean }> {
    return droneService.sendAction("hold");
  },

  async emergencyStop(): Promise<{ success: boolean }> {
    return droneService.sendAction("emergency_stop");
  },

  async uploadMission(plan: MissionPlan): Promise<{ success: boolean; mission_id: string }> {
    const { data } = await apiClient.post(`${BASE}/mission/upload`, plan);
    return data;
  },

  async executeMission(plan: MissionPlan): Promise<{ success: boolean; mission_id: string }> {
    const { data } = await apiClient.post(`${BASE}/mission/execute`, plan);
    return data;
  },

  async startMission(): Promise<{ success: boolean }> {
    const { data } = await apiClient.post(`${BASE}/mission/start`);
    return data;
  },

  async pauseMission(): Promise<{ success: boolean }> {
    const { data } = await apiClient.post(`${BASE}/mission/pause`);
    return data;
  },

  async resumeMission(): Promise<{ success: boolean }> {
    const { data } = await apiClient.post(`${BASE}/mission/resume`);
    return data;
  },

  async cancelMission(): Promise<{ success: boolean }> {
    const { data } = await apiClient.post(`${BASE}/mission/cancel`);
    return data;
  },

  async getMissionStatus(): Promise<MissionStatus> {
    const { data } = await apiClient.get(`${BASE}/mission/status`);
    return data;
  },

  async preFlightCheck(plan?: MissionPlan): Promise<PreFlightCheckResult> {
    const { data } = await apiClient.post(`${BASE}/pre-flight-check`, plan || {});
    return data;
  },

  async captureImage(): Promise<CameraCaptureResult> {
    const { data } = await apiClient.post(`${BASE}/capture`);
    return data;
  },

  async startPx4SITL(sitlPath?: string): Promise<{ success: boolean; connection: string }> {
    const { data } = await apiClient.post(`${BASE}/simulation/start-px4`, null, { params: { sitl_path: sitlPath } });
    return data;
  },

  async startArduPilotSITL(sitlPath?: string): Promise<{ success: boolean; connection: string }> {
    const { data } = await apiClient.post(`${BASE}/simulation/start-ardupilot`, null, { params: { sitl_path: sitlPath } });
    return data;
  },

  async stopSimulation(): Promise<{ success: boolean }> {
    const { data } = await apiClient.post(`${BASE}/simulation/stop`);
    return data;
  },

  async getSimulationStatus(): Promise<{ running: boolean; connection: string }> {
    const { data } = await apiClient.get(`${BASE}/simulation/status`);
    return data;
  },
};
