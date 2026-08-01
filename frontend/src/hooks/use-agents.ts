import { useMutation, useQuery } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";

export interface AgentStatus {
  agent_id: string;
  name: string;
  status: "idle" | "running" | "completed" | "error" | "offline";
  version: string;
  uptime_seconds: number;
  last_heartbeat: string;
  model_loaded: string | null;
  active_tasks: number;
  memory_usage_mb: number;
  cpu_usage_percent: number;
}

export interface AgentRunRequest {
  tower_id: string;
  inspection_type?: string;
  parameters?: Record<string, unknown>;
}

export interface AgentRunResponse {
  run_id: string;
  agent_id: string;
  status: string;
  started_at: string;
  estimated_duration_seconds: number;
}

export function useAgentStatus() {
  return useQuery({
    queryKey: ["agent-status"],
    queryFn: async (): Promise<AgentStatus> => {
      const { data } = await apiClient.get("/agent/health");
      return data;
    },
    refetchInterval: 15000,
  });
}

export function useRunInspection() {
  return useMutation({
    mutationFn: async (request: AgentRunRequest): Promise<AgentRunResponse> => {
      const { data } = await apiClient.post("/agent/inspect", request);
      return data;
    },
  });
}

export interface AgentRegistryEntry {
  name: string;
  display_name: string;
  description: string;
  capabilities: string[];
  model: string;
  is_root: boolean;
  output_key: string | null;
  health: {
    status: string;
    last_seen: string | null;
    last_task_at: string | null;
    tasks_completed: number;
    tasks_failed: number;
    avg_latency_ms: number | null;
    error: string | null;
  };
}

export interface AgentRegistryResponse {
  status: string;
  agents: AgentRegistryEntry[];
  summary: {
    total_agents: number;
    healthy: number;
    running: number;
    idle: number;
    degraded: number;
    total_tasks_executed: number;
    total_tasks_failed: number;
    success_rate: number;
  };
}

export interface WorkflowStep {
  agent_name: string;
  action: string;
  order: number;
  status: string;
  started_at: string | null;
  completed_at: string | null;
  error: string | null;
  retry_count: number;
}

export interface WorkflowExecution {
  id: string;
  name: string;
  status: string;
  steps: WorkflowStep[];
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  context_keys: string[];
  error: string | null;
  priority: number;
}

export interface TaskQueueStats {
  pending: number;
  running: number;
  completed: number;
  failed: number;
  cancelled: number;
  timed_out: number;
  queued: number;
}

export function useAgentRegistry() {
  return useQuery({
    queryKey: ["agent-registry"],
    queryFn: async (): Promise<AgentRegistryResponse> => {
      const { data } = await apiClient.get("/agent/registry");
      return data;
    },
    refetchInterval: 15000,
  });
}

export function useWorkflows(status?: string, history = false) {
  return useQuery({
    queryKey: ["agent-workflows", status, history],
    queryFn: async (): Promise<WorkflowExecution[]> => {
      const params: Record<string, string | boolean> = {};
      if (status) params.status = status;
      if (history) params.history = true;
      const { data } = await apiClient.get("/agent/workflows", { params });
      return data.workflows;
    },
    refetchInterval: 10000,
  });
}

export function useTaskQueue() {
  return useQuery({
    queryKey: ["agent-task-queue"],
    queryFn: async (): Promise<TaskQueueStats> => {
      const { data } = await apiClient.get("/agent/task-queue");
      return data.queue;
    },
    refetchInterval: 10000,
  });
}

export interface AgentEventRecord {
  type: string;
  source: string;
  data: Record<string, unknown>;
  created_at: string;
}

export function useAgentEvents(limit = 25) {
  return useQuery({
    queryKey: ["agent-events", limit],
    queryFn: async (): Promise<AgentEventRecord[]> => {
      const { data } = await apiClient.get("/agent/events", { params: { limit } });
      return data.events;
    },
    refetchInterval: 10000,
  });
}
