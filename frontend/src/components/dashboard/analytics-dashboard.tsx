"use client";

import { TrendingUp, TrendingDown, BarChart3, Activity, AlertTriangle, Clock, Building2, Target } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";

const fleetTrend = [
  { label: "Week 1", value: 82 }, { label: "Week 2", value: 84 }, { label: "Week 3", value: 83 },
  { label: "Week 4", value: 86 }, { label: "Week 5", value: 88 }, { label: "Week 6", value: 87 },
  { label: "Week 7", value: 89 }, { label: "Week 8", value: 87 },
];

const riskCategories = [
  { category: "Structural", value: 72, count: 18 },
  { category: "Corrosion", value: 82, count: 22 },
  { category: "Mechanical", value: 63, count: 15 },
  { category: "Electrical", value: 45, count: 12 },
  { category: "Environmental", value: 38, count: 9 },
  { category: "Communication", value: 51, count: 11 },
  { category: "Fatigue", value: 59, count: 14 },
  { category: "Overload", value: 29, count: 5 },
];

const maintenanceForecast = [
  { month: "Aug", scheduled: 12, urgent: 3 },
  { month: "Sep", scheduled: 18, urgent: 5 },
  { month: "Oct", scheduled: 14, urgent: 2 },
  { month: "Nov", scheduled: 20, urgent: 7 },
  { month: "Dec", scheduled: 16, urgent: 4 },
  { month: "Jan", scheduled: 22, urgent: 6 },
];

const predictionAccuracy = [
  { label: "Mon", value: 92 }, { label: "Tue", value: 94 }, { label: "Wed", value: 93 },
  { label: "Thu", value: 95 }, { label: "Fri", value: 91 }, { label: "Sat", value: 96 },
  { label: "Sun", value: 94 },
];

const towerDistribution = [
  { region: "Region 1", count: 85, health: 89 },
  { region: "Region 2", count: 72, health: 82 },
  { region: "Region 3", count: 64, health: 76 },
  { region: "Region 4", count: 58, health: 71 },
  { region: "Region 5", count: 63, health: 84 },
];

const downtimeData = [
  { month: "Mar", hours: 24 }, { month: "Apr", hours: 18 }, { month: "May", hours: 21 },
  { month: "Jun", hours: 12 }, { month: "Jul", hours: 8 }, { month: "Aug", hours: 5 },
];

const inspectionTrend = [
  { week: "W1", completed: 12, planned: 15 }, { week: "W2", completed: 14, planned: 14 },
  { week: "W3", completed: 10, planned: 16 }, { week: "W4", completed: 16, planned: 15 },
  { week: "W5", completed: 15, planned: 15 }, { week: "W6", completed: 18, planned: 16 },
  { week: "W7", completed: 13, planned: 14 }, { week: "W8", completed: 17, planned: 15 },
];

const missionTimeline = [
  { day: "Mon", missions: 5 }, { day: "Tue", missions: 7 }, { day: "Wed", missions: 4 },
  { day: "Thu", missions: 8 }, { day: "Fri", missions: 6 }, { day: "Sat", missions: 3 },
  { day: "Sun", missions: 2 },
];

function MiniLineChart({ data, color, height = 60 }: { data: { label: string; value: number }[]; color: string; height?: number }) {
  if (!data.length) return null;
  const max = Math.max(...data.map((d) => d.value));
  const min = Math.min(...data.map((d) => d.value));
  const range = max - min || 1;
  const w = 180;
  const h = height;
  const points = data.map((d, i) => `${(i / (data.length - 1)) * w},${h - ((d.value - min) / range) * (h - 10) - 5}`).join(" ");
  const areaPoints = `0,${h} ${points} ${w},${h}`;

  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} className="w-full">
      <defs>
        <linearGradient id={`grad-${color.replace(/\s/g, "")}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.2" />
          <stop offset="100%" stopColor={color} stopOpacity="0.02" />
        </linearGradient>
      </defs>
      <polygon points={areaPoints} fill={`url(#grad-${color.replace(/\s/g, "")})`} opacity="0.5" />
      <polyline points={points} fill="none" stroke={color} strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" opacity="0.8" />
    </svg>
  );
}

function MiniBarChart({ data, color, height = 60 }: { data: { label: string; value: number }[]; color: string; height?: number }) {
  if (!data.length) return null;
  const max = Math.max(...data.map((d) => d.value)) || 1;
  const w = 180;

  return (
    <svg width={w} height={height} viewBox={`0 0 ${w} ${height}`} className="w-full">
      {data.map((d, i) => {
        const barW = w / data.length - 4;
        const barH = (d.value / max) * (height - 10);
        return (
          <g key={i}>
            <rect
              x={i * (w / data.length) + 2}
              y={height - barH - 5}
              width={barW}
              height={barH}
              rx={2}
              fill={color}
              opacity={0.7}
            />
          </g>
        );
      })}
    </svg>
  );
}

export function AnalyticsDashboard() {
  return (
    <>
      <div className="flex items-center gap-2 mb-4">
        <BarChart3 className="h-5 w-5 text-primary" />
        <h3 className="text-lg font-bold">Analytics Dashboard</h3>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <AnalyticCard
          icon={<Activity className="h-4 w-4" />}
          title="Fleet Health Trend"
          subtitle="8-week rolling average"
          color="text-success"
        >
          <MiniLineChart data={fleetTrend} color="hsl(var(--success))" />
          <div className="mt-2 flex items-center justify-between text-[10px]">
            <span className="text-muted-foreground">Current: 87%</span>
            <span className="text-success flex items-center gap-0.5"><TrendingUp className="h-3 w-3" /> +5%</span>
          </div>
        </AnalyticCard>

        <AnalyticCard
          icon={<AlertTriangle className="h-4 w-4" />}
          title="Risk Heatmap"
          subtitle="By category severity"
          color="text-destructive"
        >
          <MiniBarChart data={riskCategories.map((r) => ({ label: r.category, value: r.value }))} color="hsl(var(--destructive))" />
          <div className="mt-2 text-[10px] text-muted-foreground">Top risk: Corrosion (82)</div>
        </AnalyticCard>

        <AnalyticCard
          icon={<WrenchIcon />}
          title="Maintenance Forecast"
          subtitle="6-month outlook"
          color="text-chart-3"
        >
          <MiniBarChart data={maintenanceForecast.map((m) => ({ label: m.month, value: m.scheduled + m.urgent }))} color="hsl(var(--chart-3))" />
          <div className="mt-2 flex items-center justify-between text-[10px]">
            <span className="text-muted-foreground">Aug: 15 total</span>
            <span className="text-destructive">{maintenanceForecast[0].urgent} urgent</span>
          </div>
        </AnalyticCard>

        <AnalyticCard
          icon={<Target className="h-4 w-4" />}
          title="Prediction Accuracy"
          subtitle="7-day rolling"
          color="text-primary"
        >
          <MiniLineChart data={predictionAccuracy} color="hsl(var(--primary))" />
          <div className="mt-2 flex items-center justify-between text-[10px]">
            <span className="text-muted-foreground">Avg: 93.6%</span>
            <span className="text-success flex items-center gap-0.5"><TrendingUp className="h-3 w-3" /> +1.2%</span>
          </div>
        </AnalyticCard>

        <AnalyticCard
          icon={<Building2 className="h-4 w-4" />}
          title="Tower Distribution"
          subtitle="By region"
          color="text-chart-4"
        >
          <MiniBarChart data={towerDistribution.map((r) => ({ label: r.region, value: r.count }))} color="hsl(var(--chart-4))" />
          <div className="mt-2 text-[10px] text-muted-foreground">342 total across 5 regions</div>
        </AnalyticCard>

        <AnalyticCard
          icon={<Clock className="h-4 w-4" />}
          title="Downtime Trend"
          subtitle="Monthly hours"
          color="text-warning"
        >
          <MiniLineChart data={downtimeData.map(d => ({ label: d.month, value: d.hours }))} color="hsl(var(--warning))" />
          <div className="mt-2 flex items-center justify-between text-[10px]">
            <span className="text-muted-foreground">Aug: 5 hrs</span>
            <span className="text-success flex items-center gap-0.5"><TrendingDown className="h-3 w-3" /> -79%</span>
          </div>
        </AnalyticCard>

        <AnalyticCard
          icon={<Activity className="h-4 w-4" />}
          title="Inspection Trend"
          subtitle="Completed vs Planned"
          color="text-chart-5"
        >
          <div className="flex items-center gap-4 text-[10px] mb-1">
            <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-primary" /> Completed</span>
            <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-chart-3" /> Planned</span>
          </div>
          <MiniBarChart data={inspectionTrend.map((w) => ({ label: w.week, value: w.completed }))} color="hsl(var(--primary))" />
        </AnalyticCard>

        <AnalyticCard
          icon={<BarChart3 className="h-4 w-4" />}
          title="Mission Timeline"
          subtitle="Daily mission count"
          color="text-chart-2"
        >
          <MiniBarChart data={missionTimeline.map(d => ({ label: d.day, value: d.missions }))} color="hsl(var(--chart-2))" />
          <div className="mt-2 flex items-center justify-between text-[10px]">
            <span className="text-muted-foreground">Peak: Thu (8)</span>
            <span className="text-primary">Avg: 5/day</span>
          </div>
        </AnalyticCard>
      </div>
    </>
  );
}

function AnalyticCard({ icon, title, subtitle, color, children }: { icon: React.ReactNode; title: string; subtitle: string; color: string; children: React.ReactNode }) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <span className={color}>{icon}</span>
          <CardTitle className="text-sm">{title}</CardTitle>
        </div>
        <span className="text-[10px] text-muted-foreground">{subtitle}</span>
      </CardHeader>
      <CardContent>
        {children}
      </CardContent>
    </Card>
  );
}

function WrenchIcon() {
  return (
    <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
    </svg>
  );
}
