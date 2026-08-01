"use client";

import { Activity, AlertTriangle, Building2, CheckCircle2, Clock, Gauge, ShieldAlert, Calendar } from "lucide-react";
import * as React from "react";

import { RiskHeatmap } from "@/components/charts/risk-heatmap";
import { TrendChart } from "@/components/charts/trend-chart";
import { ActivityFeed } from "@/components/dashboard/activity-feed";
import { AICommandCenter } from "@/components/dashboard/ai-command-center";
import { AIOperationsPanel } from "@/components/dashboard/ai-operations-panel";
import { AnalyticsDashboard } from "@/components/dashboard/analytics-dashboard";
import { DroneConnectionWidget } from "@/components/dashboard/drone-connection-widget";
import { ExecutiveInsights } from "@/components/dashboard/executive-insights";
import { FooterStatusBar } from "@/components/dashboard/footer-status-bar";
import { LiveAgentsPanel } from "@/components/dashboard/live-agents-panel";
import { NotificationCenter } from "@/components/dashboard/notification-center";
import { SmartKpiCard } from "@/components/dashboard/smart-kpi-card";
import { TelecomMap } from "@/components/dashboard/telecom-map";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { Timeline } from "@/components/shared/timeline";
import { useDashboardRealtime } from "@/hooks/use-dashboard-realtime";

const kpiData = [
  { title: "Fleet Health", value: 87.3, icon: <Activity className="h-5 w-5" />, variant: "success" as const, trend: { value: 2.1, label: "vs last month", isUp: true } },
  { title: "Active Towers", value: 342, icon: <Building2 className="h-5 w-5" />, variant: "default" as const, trend: { value: 5, label: "vs last month", isUp: true } },
  { title: "Critical Alerts", value: 12, icon: <AlertTriangle className="h-5 w-5" />, variant: "danger" as const, trend: { value: 3, label: "vs last month", isUp: false } },
  { title: "Open Defects", value: 47, icon: <ShieldAlert className="h-5 w-5" />, variant: "warning" as const, trend: { value: 8, label: "vs last month", isUp: false } },
  { title: "Inspections Today", value: 8, icon: <CheckCircle2 className="h-5 w-5" />, variant: "success" as const, trend: { value: 0, label: "vs yesterday", isUp: true } },
  { title: "Missions Active", value: 3, icon: <Activity className="h-5 w-5" />, variant: "default" as const, trend: { value: 1, label: "vs yesterday", isUp: true } },
  { title: "Avg RUL", value: "186d", icon: <Clock className="h-5 w-5" />, variant: "success" as const },
  { title: "At-Risk Assets", value: 23, icon: <Gauge className="h-5 w-5" />, variant: "danger" as const, trend: { value: 4, label: "vs last month", isUp: false } },
];

const sparklineData = [
  [82, 84, 83, 85, 87, 86, 88, 87, 89, 88, 90, 87, 86, 88, 87],
  [320, 325, 330, 338, 340, 342, 341, 340, 342, 341, 342, 342, 342, 342, 342],
  [18, 16, 15, 14, 13, 12, 12, 11, 12, 12, 13, 12, 12, 12, 12],
  [52, 50, 49, 50, 48, 47, 47, 46, 47, 47, 48, 47, 47, 47, 47],
];

const trendData = [
  { label: "Jun 25", value: 82 }, { label: "Jun 27", value: 84 }, { label: "Jun 29", value: 83 },
  { label: "Jul 1", value: 85 }, { label: "Jul 3", value: 87 }, { label: "Jul 5", value: 86 },
  { label: "Jul 7", value: 88 }, { label: "Jul 9", value: 87 }, { label: "Jul 11", value: 89 },
  { label: "Jul 13", value: 88 }, { label: "Jul 15", value: 90 }, { label: "Jul 17", value: 87 },
  { label: "Jul 19", value: 86 }, { label: "Jul 21", value: 88 }, { label: "Jul 23", value: 87 },
  { label: "Jul 25", value: 89 }, { label: "Jul 27", value: 88 }, { label: "Jul 29", value: 86 },
  { label: "Jul 31", value: 85 }, { label: "Aug 2", value: 87 }, { label: "Aug 4", value: 88 },
  { label: "Aug 6", value: 90 }, { label: "Aug 8", value: 89 }, { label: "Aug 10", value: 87 },
  { label: "Aug 12", value: 86 }, { label: "Aug 14", value: 88 }, { label: "Aug 16", value: 87 },
  { label: "Aug 18", value: 85 }, { label: "Aug 20", value: 87 }, { label: "Aug 22", value: 88 },
  { label: "Aug 24", value: 87 },
];

const riskHeatmapData = [
  { category: "Structural", value: 72, count: 18 },
  { category: "Electrical", value: 45, count: 12 },
  { category: "Mechanical", value: 63, count: 15 },
  { category: "Environmental", value: 38, count: 9 },
  { category: "Communication", value: 51, count: 11 },
  { category: "Corrosion", value: 82, count: 22 },
  { category: "Fatigue", value: 59, count: 14 },
  { category: "Overload", value: 29, count: 5 },
];

const timelineEvents = [
  { id: "1", timestamp: "2026-07-25T08:30:00Z", title: "Fleet health scan completed", description: "All 342 towers scanned - 3 anomalies detected", type: "info" as const, actor: "Health Agent" },
  { id: "2", timestamp: "2026-07-25T07:15:00Z", title: "Inspection mission launched", description: "Drone dispatched to Tower A-127 (Region 4)", type: "success" as const, actor: "Ops Agent" },
  { id: "3", timestamp: "2026-07-25T06:00:00Z", title: "Critical defect flagged", description: "Structural crack detected on Tower G-089 - severity: high", type: "error" as const, actor: "Vision Agent" },
  { id: "4", timestamp: "2026-07-24T22:00:00Z", title: "Predictive maintenance report generated", description: "3 towers flagged for urgent maintenance", type: "warning" as const, actor: "Predict Agent" },
  { id: "5", timestamp: "2026-07-24T18:30:00Z", title: "Digital twin updated", description: "Twin version bump for 12 towers after inspection data ingestion", type: "info" as const, actor: "Twin Agent" },
  { id: "6", timestamp: "2026-07-24T15:00:00Z", title: "RUL alert triggered", description: "Tower M-034 structural component below 60-day threshold", type: "warning" as const, actor: "Predict Agent" },
];

export default function DashboardPage() {
  useDashboardRealtime();

  return (
    <div className="page-container stagger-children">
      <div className="page-header">
        <div>
          <h1 className="page-title">Executive Dashboard</h1>
          <p className="page-subtitle">Real-time fleet intelligence and operational overview</p>
        </div>
      </div>

      <AICommandCenter />

      <div className="mb-6">
        <DroneConnectionWidget />
      </div>

      <div className="grid-kpi">
        {kpiData.map((kpi, i) => (
          <SmartKpiCard
            key={i}
            title={kpi.title}
            value={kpi.value}
            icon={kpi.icon}
            variant={kpi.variant}
            trend={kpi.trend}
            sparkline={(sparklineData[i] || []).map((v) => ({ value: v }))}
            forecast={{ value: kpi.trend ? Math.abs(kpi.trend.value) : 0, label: "forecast" }}
            confidence={[96, 99, 98, 95, 97, 94, 92, 93][i]}
            lastUpdated="2 min ago"
          />
        ))}
      </div>

      <div className="grid grid-cols-1 gap-8 xl:grid-cols-2">
        <LiveAgentsPanel />
        <ActivityFeed />
      </div>

      <div className="grid grid-cols-1 gap-8 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <TelecomMap />
        </div>
        <div className="xl:col-span-1 space-y-8">
          <ExecutiveInsights />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-8 xl:grid-cols-2">
        <AIOperationsPanel />
        <NotificationCenter />
      </div>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Fleet Health Trend (30 days)</CardTitle>
          </CardHeader>
          <CardContent>
            <TrendChart data={trendData} height={220} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Risk Distribution by Category</CardTitle>
          </CardHeader>
          <CardContent>
            <RiskHeatmap data={riskHeatmapData} />
          </CardContent>
        </Card>
      </div>

      <AnalyticsDashboard />

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Agent Activity Timeline</CardTitle>
          </CardHeader>
          <CardContent>
            <Timeline events={timelineEvents} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Recent Predictions</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {[
              { tower: "Tower A-127", component: "Structural", risk: "High", due: "14 days", severity: "critical" },
              { tower: "Tower G-089", component: "Electrical", risk: "Medium", due: "45 days", severity: "medium" },
              { tower: "Tower M-034", component: "Mechanical", risk: "Critical", due: "7 days", severity: "critical" },
              { tower: "Tower K-211", component: "Corrosion", risk: "Low", due: "120 days", severity: "low" },
              { tower: "Tower S-056", component: "Fatigue", risk: "Medium", due: "60 days", severity: "medium" },
            ].map((pred, i) => (
              <div key={i} className="flex items-center justify-between border-b border-border/50 pb-3 last:border-0 last:pb-0">
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">{pred.tower}</p>
                  <p className="text-xs text-muted-foreground">{pred.component}</p>
                </div>
                <div className="ml-4 flex items-center gap-3">
                  <span className={`text-xs font-medium capitalize ${
                    pred.severity === "critical" ? "text-destructive" :
                    pred.severity === "high" ? "text-warning-foreground" :
                    pred.severity === "medium" ? "text-warning-foreground" : "text-success"
                  }`}>{pred.risk}</span>
                  <span className="text-xs text-muted-foreground">{pred.due}</span>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Upcoming Maintenance</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {[
              { tower: "Tower M-034", task: "Structural repair", date: "Aug 1, 2026", priority: "urgent" },
              { tower: "Tower A-127", task: "Routine inspection", date: "Aug 3, 2026", priority: "scheduled" },
              { tower: "Tower G-089", task: "Crack remediation", date: "Aug 5, 2026", priority: "urgent" },
              { tower: "Tower K-211", task: "Corrosion treatment", date: "Aug 12, 2026", priority: "planned" },
              { tower: "Tower S-056", task: "Component replacement", date: "Aug 18, 2026", priority: "planned" },
            ].map((item, i) => (
              <div key={i} className="flex items-center justify-between border-b border-border/50 pb-3 last:border-0 last:pb-0">
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">{item.tower}</p>
                  <p className="text-xs text-muted-foreground">{item.task}</p>
                </div>
                <div className="ml-4 flex items-center gap-3">
                  <Calendar className="h-3.5 w-3.5 text-muted-foreground" />
                  <span className="text-xs text-muted-foreground">{item.date}</span>
                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-medium capitalize ${
                    item.priority === "urgent" ? "bg-destructive/10 text-destructive" : "bg-secondary text-muted-foreground"
                  }`}>{item.priority}</span>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <FooterStatusBar />
    </div>
  );
}
