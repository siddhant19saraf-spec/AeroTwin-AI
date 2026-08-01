"use client";

import { Activity, Cloud, Drone, Gauge, Clock, ShieldCheck, Wifi } from "lucide-react";
import * as React from "react";

import { StatusIndicator } from "@/components/shared/status-indicator";
import { cn } from "@/lib/utils";
import { useDashboardStore } from "@/stores/dashboard-store";

function StatCard({ icon, label, value, className }: { icon: React.ReactNode; label: string; value: string; className?: string }) {
  return (
    <div className={cn(
      "flex items-center gap-3 rounded-2xl border border-border bg-card p-3 shadow-sm transition-all duration-200 hover:shadow-md hover:-translate-y-0.5",
      className,
    )}>
      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-primary">
        {icon}
      </div>
      <div className="min-w-0">
        <p className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">{label}</p>
        <p className="truncate text-sm font-semibold tabular-nums">{value}</p>
      </div>
    </div>
  );
}

export function AICommandCenter() {
  const { time, date, systemStatus, uptime, lastSync, aiConfidence, fleet, weatherSummary, missionStatus, fleetStatus } = useDashboardStore();

  const statusLabel = { operational: "All Systems Operational", degraded: "Degraded Performance", maintenance: "Under Maintenance" }[systemStatus];

  return (
    <div className="relative overflow-hidden rounded-3xl border border-border bg-card p-6 shadow-sm">
      {/* Decorative gradient strip */}
      <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-primary via-chart-2 to-gemini" />

      <div className="relative space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-white shadow-sm">
                <Activity className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-sm font-bold uppercase tracking-widest text-primary">AI Command Center</h2>
                <p className="text-xs text-muted-foreground">Autonomous Infrastructure Intelligence Platform</p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="text-right">
              <p className="text-xl font-bold tracking-tight tabular-nums">{time}</p>
              <p className="text-xs text-muted-foreground">{date}</p>
            </div>
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/10 text-primary">
              <Clock className="h-5 w-5" />
            </div>
          </div>
        </div>

        {/* Status pill */}
        <div className="hidden items-center gap-2 sm:flex">
          <div className="inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1.5 shadow-sm">
            <StatusIndicator status={systemStatus} size="sm" />
            <span className="text-xs font-medium text-muted-foreground">{statusLabel}</span>
          </div>
        </div>

        {/* Stats grid */}
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
          <StatCard icon={<Activity className="h-5 w-5" />} label="Fleet Status" value={`${fleet.averageHealth}% (${fleet.healthyTowers} OK)`} />
          <StatCard icon={<Drone className="h-5 w-5" />} label="Active Missions" value={`${fleet.activeMissions} drones flying`} />
          <StatCard icon={<Cloud className="h-5 w-5" />} label="Weather" value={`${weatherSummary.temperature}°C · ${weatherSummary.wind}km/h`} />
          <StatCard icon={<Gauge className="h-5 w-5" />} label="AI Confidence" value={`${aiConfidence}% accuracy`} />
          <StatCard icon={<Clock className="h-5 w-5" />} label="Uptime" value={uptime} />
          <StatCard icon={<Wifi className="h-5 w-5" />} label="Last Sync" value={lastSync} />
        </div>

        {/* Bottom status */}
        <div className="flex flex-wrap items-center gap-4 text-xs text-muted-foreground">
          <div className="flex items-center gap-1.5">
            <StatusIndicator status={fleetStatus === "healthy" ? "healthy" : fleetStatus === "attention" ? "attention" : "critical"} size="sm" />
            <span>Fleet: {fleetStatus === "healthy" ? "Healthy" : fleetStatus === "attention" ? "Needs Attention" : "Critical"}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <StatusIndicator status={missionStatus === "active" ? "active" : "idle"} size="sm" />
            <span>Mission: {missionStatus === "active" ? "Active" : "Idle"}</span>
          </div>
          <div className="flex items-center gap-1.5 text-success">
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>All safety checks passed</span>
          </div>
        </div>
      </div>
    </div>
  );
}
