import { useMutation, useQuery } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";

// ── Types ──────────────────────────────────────────────────────────────

export interface KpiValue {
  key: string;
  label: string;
  value: number;
  display: string;
  unit: string | null;
  trend: number | null;
  trend_label: string | null;
  is_up_good: boolean;
  status: "good" | "warning" | "critical" | "neutral";
}

export interface TrendPoint {
  label: string;
  value: number | null;
  secondary_value: number | null;
}

export interface Series {
  key: string;
  label: string;
  points: TrendPoint[];
}

export interface RiskMatrixCell {
  probability: string;
  impact: string;
  count: number;
  items: Record<string, unknown>[];
}

export interface RiskMatrix {
  probabilities: string[];
  impacts: string[];
  cells: RiskMatrixCell[];
  summary: Record<string, number>;
}

export interface AssetRankingRow {
  rank: number;
  tower_id: string;
  name: string;
  region: string | null;
  health_score: number | null;
  risk_score: number | null;
  risk_level: string;
  defect_count: number;
  critical_defects: number;
  open_defects: number;
  overdue_maintenance: number;
  avg_rul_days: number | null;
  status: string;
}

export interface DashboardSummary {
  generated_at: string;
  fleet: Record<string, number>;
  kpis: KpiValue[];
  series: Record<string, Series[]>;
  risk_matrix: RiskMatrix | null;
  asset_ranking: AssetRankingRow[];
  top_risks: Record<string, unknown>[];
  insights: InsightItem[];
  source: string;
}

export interface InsightItem {
  id: string;
  type: "positive" | "negative" | "warning" | "info" | "action";
  title: string;
  message: string;
  metric: string | null;
  value: string | null;
  severity: string;
}

export interface AnalyticsReport {
  period: string;
  dimension: string;
  date_from: string | null;
  date_to: string | null;
  total: number;
  series: TrendPoint[];
  breakdown: Record<string, number>;
  summary: Record<string, unknown>;
}

export interface CopilotResponse {
  question: string | null;
  summary: string;
  key_findings: string[];
  business_risks: string[];
  maintenance_priorities: string[];
  cost_optimizations: string[];
  recommended_actions: string[];
  agent: string;
}

export interface ReportRecord {
  id: string;
  tower_id: string | null;
  type: string;
  title: string;
  gcs_path: string;
  file_size_bytes: number | null;
  page_count: number | null;
  generated_by_agent: string | null;
  date_from: string | null;
  date_to: string | null;
  generated_at: string;
}

export interface ReportListResponse {
  items: ReportRecord[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface ExportJob {
  id: string;
  report_type: string;
  format: string;
  status: "pending" | "running" | "completed" | "failed";
  tower_ids: string[] | null;
  file_path: string | null;
  file_size_bytes: number | null;
  error: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface ScheduledReport {
  id: string;
  name: string;
  report_type: string;
  cadence: string;
  format: string;
  tower_ids: string[] | null;
  recipients: string[] | null;
  enabled: boolean;
  last_run_at: string | null;
  next_run_at: string | null;
  created_at: string;
}

// ── Dashboard ──────────────────────────────────────────────────────────

export function useExecutiveDashboard() {
  return useQuery({
    queryKey: ["executive-dashboard"],
    queryFn: async (): Promise<DashboardSummary> => {
      const { data } = await apiClient.get("/executive/dashboard");
      return data;
    },
    refetchInterval: 30000,
  });
}

// ── Analytics ──────────────────────────────────────────────────────────

export function useExecutiveAnalytics(
  period: string = "monthly",
  dimension: string = "missions",
) {
  return useQuery({
    queryKey: ["executive-analytics", period, dimension],
    queryFn: async (): Promise<AnalyticsReport> => {
      const { data } = await apiClient.get("/executive/analytics", {
        params: { period, dimension },
      });
      return data;
    },
    refetchInterval: 60000,
  });
}

// ── Insights ───────────────────────────────────────────────────────────

export function useExecutiveInsights() {
  return useQuery({
    queryKey: ["executive-insights"],
    queryFn: async (): Promise<{ insights: InsightItem[]; generated_at: string }> => {
      const { data } = await apiClient.get("/executive/insights");
      return data;
    },
    refetchInterval: 30000,
  });
}

// ── Copilot ────────────────────────────────────────────────────────────

export function useAskCopilot() {
  return useMutation({
    mutationFn: async (question: string): Promise<CopilotResponse> => {
      const { data } = await apiClient.post("/executive/copilot/ask", { question });
      return data;
    },
  });
}

// ── Reports ────────────────────────────────────────────────────────────

export function useExecutiveReports(
  page: number = 1,
  size: number = 20,
  reportType?: string,
) {
  return useQuery({
    queryKey: ["executive-reports", page, size, reportType],
    queryFn: async (): Promise<ReportListResponse> => {
      const params: Record<string, string | number> = { page, size };
      if (reportType) params.type = reportType;
      const { data } = await apiClient.get("/executive/reports", { params });
      return data;
    },
  });
}

export function useGenerateReport() {
  return useMutation({
    mutationFn: async (payload: {
      report_type: string;
      tower_id?: string;
      format?: string;
      date_from?: string;
      date_to?: string;
      background?: boolean;
    }): Promise<ReportRecord> => {
      const { data } = await apiClient.post("/executive/reports/generate", payload);
      return data;
    },
  });
}

// ── Exports ────────────────────────────────────────────────────────────

export function useExports(limit: number = 20) {
  return useQuery({
    queryKey: ["executive-exports", limit],
    queryFn: async (): Promise<ExportJob[]> => {
      const { data } = await apiClient.get("/executive/exports", {
        params: { limit },
      });
      return data;
    },
  });
}

export function useStartExport() {
  return useMutation({
    mutationFn: async (payload: {
      report_type: string;
      format: string;
      tower_ids?: string[];
      date_from?: string;
      date_to?: string;
    }): Promise<ExportJob> => {
      const { data } = await apiClient.post("/executive/exports", payload);
      return data;
    },
  });
}

// ── Schedules ──────────────────────────────────────────────────────────

export function useSchedules() {
  return useQuery({
    queryKey: ["executive-schedules"],
    queryFn: async (): Promise<ScheduledReport[]> => {
      const { data } = await apiClient.get("/executive/schedules");
      return data;
    },
  });
}

export function useCreateSchedule() {
  return useMutation({
    mutationFn: async (payload: {
      name: string;
      report_type: string;
      cadence: string;
      format?: string;
      tower_ids?: string[];
      recipients?: string[];
    }): Promise<ScheduledReport> => {
      const { data } = await apiClient.post("/executive/schedules", payload);
      return data;
    },
  });
}

export function useDeleteSchedule() {
  return useMutation({
    mutationFn: async (scheduleId: string): Promise<void> => {
      await apiClient.delete(`/executive/schedules/${scheduleId}`);
    },
  });
}
