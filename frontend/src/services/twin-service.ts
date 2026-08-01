import { apiClient } from "@/lib/api-client";

const BASE = "/twins";

export interface TwinState {
  id: string;
  tower_id: string;
  version: number;
  snapshot: {
    status: string;
    components: Record<string, { score: number; status: string }>;
  };
  delta: Record<string, unknown> | null;
  health_score: number | null;
  component_scores: Record<string, number> | null;
  risk_level: string | null;
  risk_score: number | null;
  created_by_agent: string | null;
  created_at: string;
}

export interface HealthSnapshot {
  tower_id: string;
  overall_score: number;
  overall_status: string;
  components: { name: string; score: number; status: string; trend: string; factors: string[] }[];
  trend: string;
  last_updated: string;
}

export interface RiskAssessment {
  tower_id: string;
  risk_score: number;
  risk_level: string;
  factors: Record<string, number>;
  contributing_issues: string[];
  top_risks: string[];
  last_updated: string;
}

export interface TimelineEntry {
  id: string;
  tower_id: string;
  event_type: string;
  timestamp: string;
  description: string;
  severity: string | null;
  actor: string | null;
  details: Record<string, unknown> | null;
  related_entity_id: string | null;
  related_entity_type: string | null;
  version: number | null;
}

export interface TimelineResponse {
  tower_id: string;
  entries: TimelineEntry[];
  total: number;
  page: number;
  size: number;
}

export interface VersionSummary {
  version: number;
  health_score: number | null;
  risk_score: number | null;
  risk_level: string | null;
  created_by_agent: string | null;
  created_at: string;
  defect_count: number;
}

export interface VersionListResponse {
  tower_id: string;
  versions: VersionSummary[];
  total: number;
  page: number;
  size: number;
}

export interface TwinDiffResponse {
  tower_id: string;
  from_version: number;
  to_version: number;
  health_change: number | null;
  risk_change: number | null;
  delta: Record<string, unknown> | null;
  summary: string | null;
  changed_values?: Record<string, { from: unknown; to: unknown }>;
}

export interface SyncLogEntry {
  id: string;
  tower_id: string;
  trigger_event: string;
  status: string;
  health_score_before: number | null;
  health_score_after: number | null;
  risk_score_before: number | null;
  risk_score_after: number | null;
  version_before: number | null;
  version_after: number | null;
  defect_count: number;
  events_emitted: string[];
  created_by_agent: string | null;
  error_message: string | null;
  duration_ms: number | null;
  created_at: string;
}

export interface SyncResult {
  tower_id: string;
  version: number;
  health_score: number | null;
  risk_score: number | null;
  risk_level: string | null;
  events_emitted: string[];
  status: string;
  message: string | null;
}

export interface SyncFromVisionRequest {
  tower_id: string;
  inspection_id: string;
  defects: Record<string, unknown>[];
  detection_count: number;
  created_by_agent?: string;
}

export interface SearchResult {
  tower_id: string;
  tower_name: string;
  region: string;
  status: string;
  health_score: number | null;
  health_status: string | null;
  risk_level: string | null;
  last_inspection: string | null;
  defect_count: number;
  twin_version: number;
}

export const twinService = {
  async searchTwins(query = "", page = 1, size = 20): Promise<{ results: SearchResult[]; total: number }> {
    const { data } = await apiClient.get(`${BASE}/search`, { params: { query, page, size } });
    return data;
  },

  async getTwinState(towerId: string): Promise<TwinState> {
    const { data } = await apiClient.get(`${BASE}/${towerId}`);
    return data;
  },

  async createTwinState(towerId: string, body: Partial<TwinState>): Promise<TwinState> {
    const { data } = await apiClient.post(`${BASE}/${towerId}`, body);
    return data;
  },

  async syncTwin(towerId: string): Promise<SyncResult> {
    const { data } = await apiClient.post(`${BASE}/${towerId}/sync`);
    return data;
  },

  async syncFromVision(towerId: string, body: SyncFromVisionRequest): Promise<SyncResult> {
    const { data } = await apiClient.post(`${BASE}/${towerId}/sync/from-vision`, body);
    return data;
  },

  async getHealth(towerId: string): Promise<HealthSnapshot> {
    const { data } = await apiClient.get(`${BASE}/${towerId}/health`);
    return data;
  },

  async getRisk(towerId: string): Promise<RiskAssessment> {
    const { data } = await apiClient.get(`${BASE}/${towerId}/risk`);
    return data;
  },

  async getTimeline(towerId: string, eventType?: string, page = 1, size = 20): Promise<TimelineResponse> {
    const params: Record<string, unknown> = { page, size };
    if (eventType) params.event_type = eventType;
    const { data } = await apiClient.get(`${BASE}/${towerId}/timeline`, { params });
    return data;
  },

  async getInspectionTimeline(towerId: string, page = 1, size = 20): Promise<TimelineResponse> {
    const { data } = await apiClient.get(`${BASE}/${towerId}/timeline/inspection`, { params: { page, size } });
    return data;
  },

  async getVersions(towerId: string, page = 1, size = 20): Promise<VersionListResponse> {
    const { data } = await apiClient.get(`${BASE}/${towerId}/versions`, { params: { page, size } });
    return data;
  },

  async compareVersions(towerId: string, fromVersion: number, toVersion: number): Promise<TwinDiffResponse> {
    const { data } = await apiClient.get(`${BASE}/${towerId}/compare`, {
      params: { from_version: fromVersion, to_version: toVersion },
    });
    return data;
  },

  async getSyncLog(towerId: string, page = 1, size = 20): Promise<{ logs: SyncLogEntry[]; total: number }> {
    const { data } = await apiClient.get(`${BASE}/${towerId}/sync-log`, { params: { page, size } });
    return data;
  },

  async getHealthTrend(towerId: string, limit = 10): Promise<{ tower_id: string; trends: unknown[] }> {
    const { data } = await apiClient.get(`${BASE}/${towerId}/trends/health`, { params: { limit } });
    return data;
  },

  async getRiskTrend(towerId: string, limit = 10): Promise<{ tower_id: string; trends: unknown[] }> {
    const { data } = await apiClient.get(`${BASE}/${towerId}/trends/risk`, { params: { limit } });
    return data;
  },

  async getConfig(): Promise<Record<string, unknown>> {
    const { data } = await apiClient.get(`${BASE}/config`);
    return data;
  },

  createWebSocket(towerId: string): WebSocket {
    const wsUrl = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/api/v1";
    const ws = new WebSocket(`${wsUrl}/twins/ws/twin/${towerId}`);
    return ws;
  },
};
