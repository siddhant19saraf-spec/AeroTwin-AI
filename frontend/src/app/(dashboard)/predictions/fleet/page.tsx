"use client";

import { Play, AlertTriangle, Heart, DollarSign, Clock, Layers, ShieldAlert } from "lucide-react";
import { useState } from "react";

import { BarChart } from "@/components/charts/bar-chart";
import { KpiCard } from "@/components/charts/kpi-card";
import { DataTable } from "@/components/shared/data-table";
import { usePredictFleet } from "@/hooks/use-predictions";
import type { PredictionInput, FleetPredictionResult } from "@/types";

const DEFAULT_TOWERS: PredictionInput[] = [
  {
    tower_id: "",
    defects: [],
    health_score: 85,
    days_since_last_inspection: 30,
    overdue_maintenance_count: 0,
    tower_age_years: 8,
  },
  {
    tower_id: "",
    defects: [],
    health_score: 85,
    days_since_last_inspection: 30,
    overdue_maintenance_count: 0,
    tower_age_years: 8,
  },
  {
    tower_id: "",
    defects: [],
    health_score: 85,
    days_since_last_inspection: 30,
    overdue_maintenance_count: 0,
    tower_age_years: 8,
  },
];

const DEFECT_OPTIONS = [
  { value: "", label: "None" },
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
  { value: "critical", label: "Critical" },
];

function SeverityBadge({ severity }: { severity?: string }) {
  const styles: Record<string, string> = {
    critical: "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400",
    high: "bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400",
    medium: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400",
    low: "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400",
  };
  const style = styles[severity ?? ""] ?? "bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-400";
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${style}`}>
      {severity ?? "N/A"}
    </span>
  );
}

export default function FleetPage() {
  const [towers, setTowers] = useState<PredictionInput[]>(DEFAULT_TOWERS);
  const [result, setResult] = useState<FleetPredictionResult | null>(null);
  const predictFleet = usePredictFleet();

  const updateTower = (index: number, field: keyof PredictionInput, value: unknown) => {
    setTowers((prev) => {
      const next = [...prev];
      next[index] = { ...next[index], [field]: value };
      return next;
    });
  };

  const updateDefect = (index: number, severity: string) => {
    setTowers((prev) => {
      const next = [...prev];
      next[index] = {
        ...next[index],
        defects: severity ? [{ severity, confidence_score: 0.85 }] : [],
      };
      return next;
    });
  };

  const handleAnalyze = async () => {
    try {
      const res = await predictFleet.mutateAsync(towers);
      setResult(res);
    } catch {
      // handled by API client toast
    }
  };

  const tableData = (result?.predictions ?? []).map((pred, i) => ({
    tower: towers[i]?.tower_id || `Tower ${i + 1}`,
    failure_prob: pred.failure ? `${(pred.failure.probability * 100).toFixed(1)}%` : "N/A",
    severity: pred.failure?.failure_severity ?? "N/A",
    rul: pred.rul?.rul_days != null ? `${pred.rul.rul_days}d` : "N/A",
    cost: pred.impact ? `$${pred.impact.total_estimated_cost.toLocaleString()}` : "N/A",
    priority: pred.impact ? pred.impact.priority_score.toFixed(1) : "N/A",
  }));

  const columns = [
    { key: "tower", header: "Tower", sortable: true },
    {
      key: "failure_prob",
      header: "Failure Prob",
      sortable: true,
      render: (_: unknown, row: Record<string, unknown>) => (
        <span className={Number(row.failure_prob) > 70 ? "font-semibold text-red-600" : Number(row.failure_prob) > 40 ? "text-amber-600" : "text-green-600"}>
          {String(row.failure_prob)}
        </span>
      ),
    },
    {
      key: "severity",
      header: "Severity",
      render: (_: unknown, row: Record<string, unknown>) => <SeverityBadge severity={String(row.severity)} />,
    },
    { key: "rul", header: "RUL", sortable: true },
    { key: "cost", header: "Est. Cost", sortable: true },
    {
      key: "priority",
      header: "Priority",
      sortable: true,
      render: (_: unknown, row: Record<string, unknown>) => {
        const p = Number(row.priority);
        return (
          <span className={`font-semibold ${p >= 70 ? "text-red-600" : p >= 40 ? "text-amber-600" : "text-green-600"}`}>
            {String(row.priority)}
          </span>
        );
      },
    },
  ];

  const riskDonutData = result
    ? [
        { label: "Critical", value: result.critical_count, color: "#ef4444" },
        { label: "Urgent", value: result.urgent_count, color: "#f97316" },
        { label: "Moderate", value: Math.max(0, result.predictions.length - result.critical_count - result.urgent_count), color: "#eab308" },
        { label: "Low", value: Math.max(0, 5 - result.predictions.length), color: "#22c55e" },
      ]
    : [];

  const healthBarData = result
    ? [
        ...result.predictions.map((pred, i) => ({
          label: (towers[i]?.tower_id || `T${i + 1}`).slice(-6),
          value: Math.round(pred.rul?.rul_days ? Math.min(100, (pred.rul.rul_days / 730) * 100) : 50),
          color: pred.rul?.rul_days && pred.rul.rul_days > 365 ? "#22c55e" : pred.rul?.rul_days && pred.rul.rul_days > 180 ? "#eab308" : "#ef4444",
        })),
      ]
    : [];

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Fleet Analysis</h1>
        <p className="page-subtitle">
          Fleet-wide predictive maintenance intelligence and health summary.
        </p>
      </div>

      {result && (
        <div className="grid-kpi stagger-children">
          <KpiCard
            title="Fleet Health"
            value={result.overall_fleet_health_score?.toFixed(1) ?? "N/A"}
            icon={<Heart className="h-5 w-5" />}
            variant={result.overall_fleet_health_score != null && result.overall_fleet_health_score >= 70 ? "success" : result.overall_fleet_health_score != null && result.overall_fleet_health_score >= 40 ? "warning" : "danger"}
          />
          <KpiCard
            title="Total Risk"
            value={result.overall_fleet_risk_score?.toFixed(1) ?? "N/A"}
            icon={<ShieldAlert className="h-5 w-5" />}
            variant={result.overall_fleet_risk_score != null && result.overall_fleet_risk_score >= 70 ? "danger" : "warning"}
          />
          <KpiCard
            title="Critical Towers"
            value={result.critical_count}
            icon={<AlertTriangle className="h-5 w-5" />}
            variant="danger"
            description="Require immediate action"
          />
          <KpiCard
            title="Urgent Towers"
            value={result.urgent_count}
            icon={<Layers className="h-5 w-5" />}
            variant="warning"
            description="Require attention soon"
          />
          <KpiCard
            title="Total Repair Cost"
            value={`$${(result.total_estimated_repair_cost / 1000).toFixed(1)}k`}
            icon={<DollarSign className="h-5 w-5" />}
            description="Estimated across fleet"
          />
          <KpiCard
            title="Total Downtime"
            value={`${result.total_estimated_downtime_hours.toFixed(1)}h`}
            icon={<Clock className="h-5 w-5" />}
            description="Estimated downtime"
          />
        </div>
      )}

      <div className="glass-card p-5">
        <div className="section-header">
          <h2 className="section-title">Tower Inputs</h2>
          <span className="text-xs text-muted-foreground">Configure up to 3 towers for fleet analysis</span>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {towers.map((tower, i) => (
            <div key={i} className="rounded-lg border border-border p-4">
              <h3 className="mb-3 text-sm font-semibold">Tower {i + 1}</h3>
              <div className="space-y-3">
                <div>
                  <label className="mb-1 block text-xs text-muted-foreground">Tower ID</label>
                  <input
                    type="text"
                    value={tower.tower_id}
                    onChange={(e) => updateTower(i, "tower_id", e.target.value)}
                    className="w-full rounded-lg border border-border bg-background px-3 py-1.5 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
                    placeholder="e.g. TWR-001"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-muted-foreground">Defect Severity</label>
                  <select
                    value={String(tower.defects?.[0]?.severity ?? "")}
                    onChange={(e) => updateDefect(i, e.target.value)}
                    className="w-full rounded-lg border border-border bg-background px-3 py-1.5 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
                  >
                    {DEFECT_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>{opt.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs text-muted-foreground">Health Score</label>
                  <input
                    type="number"
                    min={0}
                    max={100}
                    value={tower.health_score ?? 85}
                    onChange={(e) => updateTower(i, "health_score", Number(e.target.value))}
                    className="w-full rounded-lg border border-border bg-background px-3 py-1.5 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="mb-1 block text-xs text-muted-foreground">Days Since Inspection</label>
                    <input
                      type="number"
                      min={0}
                      value={tower.days_since_last_inspection}
                      onChange={(e) => updateTower(i, "days_since_last_inspection", Number(e.target.value))}
                      className="w-full rounded-lg border border-border bg-background px-3 py-1.5 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-muted-foreground">Tower Age (yrs)</label>
                    <input
                      type="number"
                      min={0}
                      value={tower.tower_age_years}
                      onChange={(e) => updateTower(i, "tower_age_years", Number(e.target.value))}
                      className="w-full rounded-lg border border-border bg-background px-3 py-1.5 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
                    />
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
        <div className="mt-4 flex justify-center">
          <button
            onClick={handleAnalyze}
            disabled={predictFleet.isPending}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-6 py-2.5 text-sm font-medium text-primary-foreground transition-all hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {predictFleet.isPending ? (
              <>
                <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                </svg>
                Analyzing Fleet...
              </>
            ) : (
              <>
                <Play className="h-4 w-4" />
                Run Fleet Analysis
              </>
            )}
          </button>
        </div>
      </div>

      {result && result.predictions.length > 0 && (
        <>
          <div>
            <h2 className="section-title mb-4">Per-Tower Predictions</h2>
            <DataTable columns={columns} data={tableData} pageSize={5} />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="glass-card p-5">
              <div className="section-header">
                <h2 className="section-title">Risk Distribution</h2>
              </div>
              <div className="flex items-center justify-center py-4">
                <div className="relative h-48 w-48">
                  <svg viewBox="0 0 100 100" className="h-full w-full">
                    {riskDonutData.map((d, i) => {
                      const total = riskDonutData.reduce((s, x) => s + x.value, 0) || 1;
                      const percentage = d.value / total;
                      const circumference = 2 * Math.PI * 38;
                      const dashLength = circumference * percentage;
                      const dashOffset = 2 * Math.PI * 38 * (1 - riskDonutData.slice(0, i).reduce((s, x) => s + x.value / total, 0));
                      return (
                        <circle
                          key={i}
                          cx="50"
                          cy="50"
                          r="38"
                          fill="none"
                          stroke={d.color}
                          strokeWidth="12"
                          strokeDasharray={`${dashLength} ${circumference - dashLength}`}
                          strokeDashoffset={-dashOffset}
                          transform="rotate(-90 50 50)"
                          className="transition-all duration-700"
                        />
                      );
                    })}
                  </svg>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {riskDonutData.map((d, i) => (
                  <div key={i} className="flex items-center gap-2 text-sm">
                    <span className="h-3 w-3 shrink-0 rounded-full" style={{ backgroundColor: d.color }} />
                    <span className="text-muted-foreground">{d.label}</span>
                    <span className="ml-auto font-medium">{d.value}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="glass-card p-5">
              <div className="section-header">
                <h2 className="section-title">Health Overview</h2>
              </div>
              <BarChart data={healthBarData} height={180} />
              <p className="mt-2 text-center text-xs text-muted-foreground">
                RUL-based health percentage per tower
              </p>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
