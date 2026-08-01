"use client";

import { BarChart3, TrendingUp, Filter, Building2 } from "lucide-react";
import { useState } from "react";

import { TrendChart } from "@/components/charts/trend-chart";
import { PageHeader } from "@/components/shared/page-header";
import { useExecutiveAnalytics, type AnalyticsReport } from "@/hooks/use-executive";
import { cn } from "@/lib/utils";

const periods = [
  { key: "daily", label: "Daily" },
  { key: "weekly", label: "Weekly" },
  { key: "monthly", label: "Monthly" },
  { key: "quarterly", label: "Quarterly" },
  { key: "yearly", label: "Yearly" },
];

const dimensions = [
  { key: "missions", label: "Missions", icon: Building2 },
  { key: "inspections", label: "Inspections", icon: Filter },
  { key: "failures", label: "Failures", icon: TrendingUp },
  { key: "maintenance", label: "Maintenance", icon: BarChart3 },
];

function AnalyticsSummary({ report }: { report: AnalyticsReport }) {
  const entries = Object.entries(report.summary || {});
  if (entries.length === 0) return null;

  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {entries.map(([key, val]) => (
        <div key={key} className="rounded-lg border bg-card p-3">
          <p className="text-[10px] font-medium uppercase text-muted-foreground">
            {key.replace(/_/g, " ")}
          </p>
          <p className="mt-1 text-lg font-bold text-foreground">{String(val)}</p>
        </div>
      ))}
    </div>
  );
}

function BreakdownChart({ breakdown }: { breakdown: Record<string, number> }) {
  const entries = Object.entries(breakdown).slice(0, 12);
  if (entries.length === 0) return null;
  const max = Math.max(...entries.map(([, v]) => v), 1);

  return (
    <div className="rounded-lg border bg-card p-4">
      <h3 className="mb-3 text-sm font-semibold">Breakdown</h3>
      <div className="space-y-2">
        {entries.map(([label, count]) => (
          <div key={label} className="flex items-center gap-3">
            <span className="w-24 truncate text-xs text-muted-foreground" title={label}>{label}</span>
            <div className="flex-1 h-4 rounded bg-muted overflow-hidden">
              <div
                className="h-full rounded bg-primary transition-all"
                style={{ width: `${(count / max) * 100}%` }}
              />
            </div>
            <span className="w-8 text-right text-xs font-medium">{count}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function AnalyticsPage() {
  const [period, setPeriod] = useState("monthly");
  const [dimension, setDimension] = useState("missions");
  const { data: report, isLoading } = useExecutiveAnalytics(period, dimension);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics Center"
        description="Fleet performance trends across missions, inspections, failures, and maintenance"
      />

      <div className="flex flex-wrap items-center gap-3">
        <div className="flex gap-1">
          {periods.map((p) => (
            <button
              key={p.key}
              onClick={() => setPeriod(p.key)}
              className={cn(
                "rounded-md px-3 py-1.5 text-xs font-medium transition-colors",
                period === p.key
                  ? "bg-primary text-primary-foreground"
                  : "border bg-card text-muted-foreground hover:bg-muted",
              )}
            >
              {p.label}
            </button>
          ))}
        </div>
        <div className="h-5 w-px bg-border" />
        <div className="flex gap-1">
          {dimensions.map((d) => (
            <button
              key={d.key}
              onClick={() => setDimension(d.key)}
              className={cn(
                "rounded-md px-3 py-1.5 text-xs font-medium transition-colors",
                dimension === d.key
                  ? "bg-primary text-primary-foreground"
                  : "border bg-card text-muted-foreground hover:bg-muted",
              )}
            >
              {d.label}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="flex h-48 items-center justify-center text-sm text-muted-foreground">
          Loading analytics...
        </div>
      ) : report ? (
        <>
          <div className="rounded-lg border bg-card p-4">
            <div className="flex items-center justify-between border-b pb-3">
              <div>
                <h3 className="text-sm font-semibold capitalize">
                  {report.dimension} Analytics — {report.period}
                </h3>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  Total: <strong className="text-foreground">{report.total}</strong>
                  {report.date_from && ` from ${report.date_from}`}
                </p>
              </div>
              <span className="rounded-full bg-primary/10 px-2.5 py-0.5 text-[10px] font-medium text-primary">
                {report.total} events
              </span>
            </div>
            <div className="mt-4">
              <TrendChart
                data={report.series
                  .filter((p) => p.value !== null)
                  .map((p) => ({ label: p.label, value: p.value! }))}
                height={200}
              />
            </div>
          </div>
          <AnalyticsSummary report={report} />
          <BreakdownChart breakdown={report.breakdown} />
        </>
      ) : null}
    </div>
  );
}
