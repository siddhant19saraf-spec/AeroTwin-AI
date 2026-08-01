"use client";

import {
  Activity,
  BarChart3,
  Building2,
  CheckCircle2,
  Clock,
  Eye,
  Shield,
  TrendingDown,
  TrendingUp,
  AlertTriangle,
  Target,
  Zap,
  MessageSquare,
} from "lucide-react";
import { useState } from "react";

import { KpiCard } from "@/components/charts/kpi-card";
import { RiskHeatmap } from "@/components/charts/risk-heatmap";
import { TrendChart } from "@/components/charts/trend-chart";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import {
  useExecutiveDashboard,
  useAskCopilot,
  type KpiValue,
  type AssetRankingRow,
  type InsightItem,
} from "@/hooks/use-executive";
import { cn } from "@/lib/utils";

const kpiIcons: Record<string, React.ElementType> = {
  fleet_health: Activity,
  asset_health: Building2,
  mission_success: CheckCircle2,
  critical_assets: AlertTriangle,
  inspection_coverage: Eye,
  maintenance_backlog: Clock,
  risk_score: Shield,
  system_availability: Zap,
};

const kpiColors: Record<string, "default" | "success" | "warning" | "danger"> = {
  fleet_health: "default",
  asset_health: "default",
  mission_success: "success",
  critical_assets: "danger",
  inspection_coverage: "success",
  maintenance_backlog: "warning",
  risk_score: "warning",
  system_availability: "success",
};

function KpiGrid({ kpis }: { kpis: KpiValue[] }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {kpis.map((kpi) => {
        const Icon = kpiIcons[kpi.key] || BarChart3;
        return (
          <KpiCard
            key={kpi.key}
            title={kpi.label}
            value={kpi.display}
            icon={<Icon className="h-4 w-4" />}
            trend={
              kpi.trend !== null
                ? { value: kpi.trend, label: kpi.trend_label || "", isUp: kpi.is_up_good }
                : undefined
            }
            variant={kpiColors[kpi.key] || "default"}
          />
        );
      })}
    </div>
  );
}

function TrendPanel({ series }: { series: Record<string, { key: string; label: string; points: { label: string; value: number | null }[] }[]> }) {
  const [activeTab, setActiveTab] = useState<string>("fleet_health_trend");
  const tabs = [
    { key: "fleet_health_trend", label: "Fleet Health" },
    { key: "missions_trend", label: "Missions" },
    { key: "inspections_trend", label: "Inspections" },
    { key: "defects_trend", label: "Defects" },
  ];

  const activeSeries = series[activeTab] || [];
  const points = activeSeries[0]?.points || [];

  return (
    <div className="rounded-lg border bg-card p-4">
      <div className="flex items-center gap-2 border-b pb-3">
        <TrendingUp className="h-4 w-4 text-muted-foreground" />
        <h3 className="font-semibold text-sm">Trend Analytics</h3>
      </div>
      <div className="mt-3 flex gap-1">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={cn(
              "rounded-md px-3 py-1 text-xs font-medium transition-colors",
              activeTab === tab.key
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:bg-muted",
            )}
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div className="mt-4">
        <TrendChart
          data={points.filter((p): p is { label: string; value: number } => p.value !== null)}
          height={180}
        />
      </div>
    </div>
  );
}

function RiskMatrixPanel({ matrix }: { matrix: { cells: { probability: string; impact: string; count: number }[]; probabilities: string[]; impacts: string[]; summary: Record<string, number> } | null }) {
  if (!matrix) return null;

  const heatmapData = matrix.cells
    .filter((c) => c.count > 0)
    .map((c) => ({
      category: `${c.probability} / ${c.impact}`,
      value: ["low", "medium", "high", "critical"].indexOf(c.probability) * 25 + ["low", "medium", "high", "critical"].indexOf(c.impact) * 25,
      count: c.count,
    }));

  return (
    <div className="rounded-lg border bg-card p-4">
      <div className="flex items-center gap-2 border-b pb-3">
        <Shield className="h-4 w-4 text-muted-foreground" />
        <h3 className="font-semibold text-sm">Risk Matrix</h3>
      </div>
      <div className="mt-3">
        <RiskHeatmap data={heatmapData} />
      </div>
      <div className="mt-3 flex gap-3 text-xs text-muted-foreground">
        {Object.entries(matrix.summary).map(([key, val]) => (
          <span key={key}>
            {key.replace(/_/g, " ")}: <strong className="text-foreground">{String(val)}</strong>
          </span>
        ))}
      </div>
    </div>
  );
}

function AssetRankingTable({ assets }: { assets: AssetRankingRow[] }) {
  return (
    <div className="rounded-lg border bg-card">
      <div className="flex items-center gap-2 border-b p-4">
        <Building2 className="h-4 w-4 text-muted-foreground" />
        <h3 className="font-semibold text-sm">Asset Ranking</h3>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b bg-muted/50 text-left text-muted-foreground">
              <th className="px-4 py-2 font-medium">#</th>
              <th className="px-4 py-2 font-medium">Asset</th>
              <th className="px-4 py-2 font-medium">Health</th>
              <th className="px-4 py-2 font-medium">Risk</th>
              <th className="px-4 py-2 font-medium">Open</th>
              <th className="px-4 py-2 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {assets.slice(0, 10).map((row) => (
              <tr key={row.tower_id} className="border-b last:border-0">
                <td className="px-4 py-2 text-muted-foreground">{row.rank}</td>
                <td className="px-4 py-2 font-medium">{row.name}</td>
                <td className="px-4 py-2">
                  {row.health_score !== null ? (
                    <span className={cn("font-medium", row.health_score >= 80 ? "text-green-600" : row.health_score >= 60 ? "text-amber-600" : "text-red-600")}>
                      {row.health_score}%
                    </span>
                  ) : (
                    <span className="text-muted-foreground">—</span>
                  )}
                </td>
                <td className="px-4 py-2">
                  <StatusBadge
                    status={
                      row.risk_level === "critical"
                        ? "critical"
                        : row.risk_level === "high"
                          ? "high"
                          : row.risk_level === "low"
                            ? "low"
                            : "inactive"
                    }
                  />
                </td>
                <td className="px-4 py-2">{row.open_defects}</td>
                <td className="px-4 py-2">
                  <StatusBadge status={row.status === "active" ? "active" : "inactive"} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function InsightsPanel({ insights }: { insights: InsightItem[] }) {
  const iconMap: Record<string, React.ElementType> = {
    positive: CheckCircle2,
    negative: TrendingDown,
    warning: AlertTriangle,
    action: Target,
    info: Eye,
  };

  const colorMap: Record<string, string> = {
    positive: "border-l-green-500 bg-green-50 dark:bg-green-950/20",
    negative: "border-l-red-500 bg-red-50 dark:bg-red-950/20",
    warning: "border-l-amber-500 bg-amber-50 dark:bg-amber-950/20",
    action: "border-l-blue-500 bg-blue-50 dark:bg-blue-950/20",
    info: "border-l-slate-500 bg-slate-50 dark:bg-slate-950/20",
  };

  return (
    <div className="rounded-lg border bg-card p-4">
      <div className="flex items-center gap-2 border-b pb-3">
        <Eye className="h-4 w-4 text-muted-foreground" />
        <h3 className="font-semibold text-sm">Executive Insights</h3>
      </div>
      <div className="mt-3 space-y-2">
        {insights.slice(0, 6).map((insight) => {
          const Icon = iconMap[insight.type] || Eye;
          return (
            <div
              key={insight.id}
              className={cn("border-l-4 rounded-r-md p-3", colorMap[insight.type] || colorMap.info)}
            >
              <div className="flex items-start gap-2">
                <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                <div>
                  <p className="text-xs font-medium">{insight.title}</p>
                  <p className="mt-0.5 text-xs text-muted-foreground">{insight.message}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function CopilotPanel() {
  const [question, setQuestion] = useState("");
  const { mutate, data, isPending } = useAskCopilot();

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (question.trim()) mutate(question.trim());
  };

  return (
    <div className="rounded-lg border bg-card p-4">
      <div className="flex items-center gap-2 border-b pb-3">
        <MessageSquare className="h-4 w-4 text-muted-foreground" />
        <h3 className="font-semibold text-sm">AI Executive Copilot</h3>
      </div>
      <form onSubmit={handleSubmit} className="mt-3 flex gap-2">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about fleet health, risks, maintenance..."
          className="flex-1 rounded-md border bg-background px-3 py-1.5 text-xs outline-none focus:ring-1 focus:ring-primary"
        />
        <button
          type="submit"
          disabled={isPending || !question.trim()}
          className="rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
        >
          {isPending ? "Thinking..." : "Ask"}
        </button>
      </form>
      {data && (
        <div className="mt-3 space-y-2 text-xs">
          <p className="font-medium text-foreground">{data.summary}</p>
          {data.key_findings.length > 0 && (
            <div>
              <p className="text-muted-foreground font-medium">Key Findings</p>
              <ul className="mt-1 space-y-0.5 pl-4 list-disc text-muted-foreground">
                {data.key_findings.map((f, i) => <li key={i}>{f}</li>)}
              </ul>
            </div>
          )}
          {data.business_risks.length > 0 && (
            <div>
              <p className="text-muted-foreground font-medium">Business Risks</p>
              <ul className="mt-1 space-y-0.5 pl-4 list-disc text-muted-foreground">
                {data.business_risks.map((r, i) => <li key={i}>{r}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function ExecutiveDashboardPage() {
  const { data: dashboard, isLoading, error } = useExecutiveDashboard();

  if (isLoading) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="text-sm text-muted-foreground">Loading executive dashboard...</div>
      </div>
    );
  }

  if (error || !dashboard) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="text-sm text-destructive">Failed to load executive dashboard</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Dashboard"
        description="Fleet health, risk intelligence, and operational KPIs"
      />
      <KpiGrid kpis={dashboard.kpis} />
      <div className="grid gap-6 lg:grid-cols-2">
        <TrendPanel series={dashboard.series} />
        <RiskMatrixPanel matrix={dashboard.risk_matrix} />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <AssetRankingTable assets={dashboard.asset_ranking} />
        <InsightsPanel insights={dashboard.insights} />
      </div>
      <CopilotPanel />
    </div>
  );
}
