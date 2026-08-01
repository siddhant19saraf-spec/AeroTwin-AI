import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";

// ── Types ──────────────────────────────────────────────────────────────

export interface MLModelRecord {
  id: string;
  name: string;
  family: string;
  task_type: string;
  framework: string;
  version: string;
  state: "experimental" | "staging" | "production" | "deprecated" | "archived";
  description: string | null;
  artifact_uri: string | null;
  metrics: Record<string, number>;
  hyperparameters: Record<string, unknown>;
  feature_importance: { feature: string; importance: number }[];
  input_schema: Record<string, unknown>;
  output_schema: Record<string, unknown>;
  evaluation_summary: Record<string, unknown> | null;
  parent_version: string | null;
  training_job_id: string | null;
  dataset_id: string | null;
  created_by: string | null;
  created_at: string;
  updated_at: string;
}

export interface MLDatasetRecord {
  id: string;
  name: string;
  dataset_type: string;
  version: string;
  description: string | null;
  total_examples: number;
  splits: Record<string, number>;
  class_distribution: Record<string, number> | null;
  storage_uri: string | null;
  checksum: string | null;
  status: "draft" | "ready" | "archived";
  created_by: string | null;
  created_at: string;
  updated_at: string;
}

export interface TrainingJobRecord {
  id: string;
  model_name: string;
  algorithm: string;
  dataset_id: string | null;
  status: "queued" | "running" | "succeeded" | "failed" | "cancelled";
  hyperparameters: Record<string, unknown>;
  metrics: Record<string, number> | null;
  feature_importance: { feature: string; importance: number }[] | null;
  artifact_uri: string | null;
  model_version: string | null;
  error_message: string | null;
  duration_seconds: number | null;
  created_by: string | null;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface DeploymentRecord {
  id: string;
  model_id: string;
  model_version: string;
  environment: string;
  strategy: "stable" | "canary" | "ab";
  traffic_percentage: number;
  is_active: boolean;
  deployed_by: string | null;
  deactivated_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface MetricRecord {
  id: string;
  model_id: string;
  model_version: string;
  metric_type: string;
  metric_name: string;
  value: number;
  threshold: number | null;
  status: "ok" | "warning" | "critical";
  details: Record<string, unknown> | null;
  window_start: string;
  window_end: string;
  created_at: string;
}

export interface FeedbackRecord {
  id: string;
  model_id: string | null;
  model_version: string | null;
  prediction_id: string | null;
  rating: number | null;
  is_correct: boolean | null;
  comment: string | null;
  created_by: string | null;
  resolved: boolean;
  created_at: string;
}

export interface DriftReport {
  model_id: string;
  model_version: string;
  checked_at: string;
  data_drift: number | null;
  data_drift_status: string;
  prediction_drift: number | null;
  prediction_drift_status: string;
  accuracy_drop: number | null;
  accuracy_drop_status: string;
  latency: number | null;
  latency_status: string;
  error_rate: number | null;
  error_rate_status: string;
  overall_status: "ok" | "warning" | "critical";
  findings: { name: string; value: number; status: string; threshold: number | null }[];
}

export interface ModelCompare {
  model_id_a: string;
  model_id_b: string;
  verdict: string;
  differences: { metric: string; a_value: number; b_value: number; a_relative: string }[];
}

// ── Model Registry ─────────────────────────────────────────────────────

export function useMLModels(family?: string, state?: string) {
  return useQuery({
    queryKey: ["ml-models", family, state],
    queryFn: async (): Promise<MLModelRecord[]> => {
      const { data } = await apiClient.get("/mlops/models", { params: { family, state } });
      return data;
    },
    refetchInterval: 30000,
  });
}

export function useMLModel(modelId: string | null) {
  return useQuery({
    queryKey: ["ml-model", modelId],
    queryFn: async (): Promise<MLModelRecord> => {
      const { data } = await apiClient.get(`/mlops/models/${modelId}`);
      return data;
    },
    enabled: !!modelId,
  });
}

export function useUpdateModelState() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: { modelId: string; state: string }): Promise<MLModelRecord> => {
      const { data } = await apiClient.patch(`/mlops/models/${payload.modelId}/state`, {
        state: payload.state,
      });
      return data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ml-models"] }),
  });
}

export function useRollbackModel() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (modelId: string): Promise<MLModelRecord> => {
      const { data } = await apiClient.post(`/mlops/models/${modelId}/rollback`);
      return data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ml-models"] }),
  });
}

export function useEvaluateModel() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (modelId: string) => {
      const { data } = await apiClient.get(`/mlops/models/${modelId}/evaluate`);
      return data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ml-model"] }),
  });
}

export function useCompareModels() {
  return useMutation({
    mutationFn: async (payload: { model_id_a: string; model_id_b: string }): Promise<ModelCompare> => {
      const { data } = await apiClient.post("/mlops/models/compare", payload);
      return data;
    },
  });
}

// ── Datasets ───────────────────────────────────────────────────────────

export function useMLDatasets(datasetType?: string, status?: string) {
  return useQuery({
    queryKey: ["ml-datasets", datasetType, status],
    queryFn: async (): Promise<MLDatasetRecord[]> => {
      const { data } = await apiClient.get("/mlops/datasets", { params: { dataset_type: datasetType, status } });
      return data;
    },
    refetchInterval: 30000,
  });
}

export function useCreateDataset() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: {
      name: string;
      dataset_type: string;
      total_examples?: number;
      splits?: Record<string, number>;
      class_distribution?: Record<string, number>;
      description?: string;
    }): Promise<MLDatasetRecord> => {
      const { data } = await apiClient.post("/mlops/datasets", payload);
      return data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ml-datasets"] }),
  });
}

export function useUpdateDatasetStatus() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: { datasetId: string; status: string }): Promise<MLDatasetRecord> => {
      const { data } = await apiClient.patch(`/mlops/datasets/${payload.datasetId}/status`, {
        status: payload.status,
      });
      return data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ml-datasets"] }),
  });
}

// ── Training Jobs ──────────────────────────────────────────────────────

export function useTrainingJobs(status?: string) {
  return useQuery({
    queryKey: ["ml-training-jobs", status],
    queryFn: async (): Promise<TrainingJobRecord[]> => {
      const { data } = await apiClient.get("/mlops/training/jobs", { params: { status } });
      return data;
    },
    refetchInterval: 10000,
  });
}

export function useSubmitTrainingJob() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: {
      model_name: string;
      algorithm: string;
      dataset_id: string;
      hyperparameters?: Record<string, unknown>;
    }): Promise<TrainingJobRecord> => {
      const { data } = await apiClient.post("/mlops/training/jobs", payload);
      return data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ml-training-jobs"] }),
  });
}

export function useRunTrainingJob() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (jobId: string): Promise<TrainingJobRecord> => {
      const { data } = await apiClient.post(`/mlops/training/jobs/${jobId}/run`);
      return data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ml-training-jobs"] }),
  });
}

export function useCancelTrainingJob() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (jobId: string): Promise<TrainingJobRecord> => {
      const { data } = await apiClient.post(`/mlops/training/jobs/${jobId}/cancel`);
      return data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ml-training-jobs"] }),
  });
}

// ── Deployments ────────────────────────────────────────────────────────

export function useDeployments(activeOnly = false) {
  return useQuery({
    queryKey: ["ml-deployments", activeOnly],
    queryFn: async (): Promise<DeploymentRecord[]> => {
      const { data } = await apiClient.get("/mlops/deployments", { params: { active_only: activeOnly } });
      return data;
    },
    refetchInterval: 30000,
  });
}

export function useCreateDeployment() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: {
      model_id: string;
      strategy?: string;
      traffic_percentage?: number;
    }): Promise<DeploymentRecord> => {
      const { data } = await apiClient.post("/mlops/deployments", payload);
      return data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["ml-deployments"] });
      queryClient.invalidateQueries({ queryKey: ["ml-models"] });
    },
  });
}

export function useResolveDeployment() {
  return useMutation({
    mutationFn: async (payload: { family: string; routing_key?: string }) => {
      const { data } = await apiClient.get("/mlops/deployments/resolve", { params: payload });
      return data;
    },
  });
}

// ── Monitoring / Drift ─────────────────────────────────────────────────

export function useModelMonitoring(modelId: string | null) {
  return useQuery({
    queryKey: ["ml-monitoring", modelId],
    queryFn: async (): Promise<{ model_id: string; model_version: string; metrics: Record<string, { value: number; status: string; threshold: number | null; checked_at: string }> }> => {
      const { data } = await apiClient.get(`/mlops/monitoring/models/${modelId}`);
      return data;
    },
    enabled: !!modelId,
    refetchInterval: 15000,
  });
}

export function useRunDriftCheck() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: { modelId: string; accuracy?: number; class_frequencies?: Record<string, number> }): Promise<DriftReport> => {
      const { data } = await apiClient.post(`/mlops/monitoring/models/${payload.modelId}/check`, {
        accuracy: payload.accuracy,
        class_frequencies: payload.class_frequencies,
      });
      return data;
    },
    onSuccess: (_, vars) => queryClient.invalidateQueries({ queryKey: ["ml-monitoring", vars.modelId] }),
  });
}

export function useMonitoringHistory(modelId: string | null, limit = 20) {
  return useQuery({
    queryKey: ["ml-monitoring-history", modelId, limit],
    queryFn: async (): Promise<MetricRecord[]> => {
      const { data } = await apiClient.get(`/mlops/monitoring/models/${modelId}/history`, { params: { limit } });
      return data;
    },
    enabled: !!modelId,
    refetchInterval: 30000,
  });
}

// ── Feedback ───────────────────────────────────────────────────────────

export function useFeedback(modelId?: string) {
  return useQuery({
    queryKey: ["ml-feedback", modelId],
    queryFn: async (): Promise<FeedbackRecord[]> => {
      const { data } = await apiClient.get("/mlops/feedback", { params: { model_id: modelId } });
      return data;
    },
    refetchInterval: 30000,
  });
}

export function useCreateFeedback() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: {
      model_id?: string;
      model_version?: string;
      prediction_id?: string;
      rating?: number;
      is_correct?: boolean;
      comment?: string;
    }): Promise<FeedbackRecord> => {
      const { data } = await apiClient.post("/mlops/feedback", payload);
      return data;
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ml-feedback"] }),
  });
}

// ── Agent Advisor ──────────────────────────────────────────────────────

export function useAskMLOpsAdvisor() {
  return useMutation({
    mutationFn: async (message: string) => {
      const { data } = await apiClient.post("/mlops/agent/query", { message });
      return data as { message: string; response: string | null; mode: string | null };
    },
  });
}
