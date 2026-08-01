"use client";

import { Cpu, HardDrive, PlayCircle, CheckCircle2, XCircle, Clock, ListOrdered, Gauge } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { cn } from "@/lib/utils";
import { useDashboardStore } from "@/stores/dashboard-store";

function ResourceBar({ label, value, color, icon }: { label: string; value: number; color: string; icon: React.ReactNode }) {
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5">
          <span className={cn("h-3 w-3", color)}>{icon}</span>
          <span className="text-[11px] font-medium text-muted-foreground">{label}</span>
        </div>
        <span className="text-[11px] font-semibold">{value}%</span>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-muted">
        <div
          className={cn("h-full rounded-full transition-all duration-700", value > 80 ? "bg-destructive" : value > 60 ? "bg-warning" : "bg-success")}
          style={{ width: `${value}%` }}
        />
      </div>
    </div>
  );
}

export function AIOperationsPanel() {
  const metrics = useDashboardStore((s) => s.metrics);

  const statItems = [
    { icon: PlayCircle, label: "Active", value: metrics.activeWorkflows, color: "text-primary" },
    { icon: ListOrdered, label: "Queued", value: metrics.queuedJobs, color: "text-chart-3" },
    { icon: CheckCircle2, label: "Completed", value: metrics.completedJobs, color: "text-success" },
    { icon: XCircle, label: "Failed", value: metrics.failedJobs, color: metrics.failedJobs > 0 ? "text-destructive" : "text-muted-foreground" },
  ];

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Gauge className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">AI Operations</CardTitle>
        </div>
        <span className="rounded-full bg-primary/10 px-2 py-0.5 text-[10px] font-medium text-primary">{metrics.avgProcessingTime}s avg</span>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-2">
          {statItems.map((item) => (
            <div key={item.label} className="flex items-center gap-2 rounded-lg border border-border/30 p-2.5">
              <div className={cn("flex h-7 w-7 items-center justify-center rounded-full bg-muted", item.color)}>
                <item.icon className="h-3.5 w-3.5" />
              </div>
              <div>
                <p className="text-[18px] font-bold">{item.value}</p>
                <p className="text-[10px] text-muted-foreground">{item.label}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="space-y-3">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">Resource Utilization</p>
          <ResourceBar label="CPU" value={metrics.cpu} color="text-blue-500" icon={<Cpu className="h-3 w-3" />} />
          <ResourceBar label="GPU" value={metrics.gpu} color="text-purple-500" icon={<GpuIcon />} />
          <ResourceBar label="Memory" value={metrics.memory} color="text-chart-5" icon={<HardDrive className="h-3 w-3" />} />
        </div>

        <div className="flex items-center justify-between rounded-lg border border-border/30 p-2.5">
          <div className="flex items-center gap-2">
            <Clock className="h-3.5 w-3.5 text-muted-foreground" />
            <span className="text-[11px] text-muted-foreground">Queue Length</span>
          </div>
          <span className="text-sm font-semibold">{metrics.queueLength} jobs</span>
        </div>
      </CardContent>
    </Card>
  );
}

function GpuIcon() {
  return (
    <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <rect x="2" y="3" width="20" height="14" rx="2" /><line x1="8" y1="21" x2="16" y2="21" /><line x1="12" y1="17" x2="12" y2="21" />
    </svg>
  );
}
