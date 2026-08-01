"use client";

import { GitBranch, Cloud } from "lucide-react";
import * as React from "react";

import { cn } from "@/lib/utils";
import { useDashboardStore } from "@/stores/dashboard-store";

const serviceLabels: Record<string, string> = {
  backend: "Backend",
  database: "Database",
  redis: "Redis",
  websocket: "WebSocket",
  adk: "Google ADK",
  api: "API Gateway",
};

const statusColors: Record<string, string> = {
  operational: "bg-success shadow-[0_0_6px] shadow-success/50",
  degraded: "bg-warning shadow-[0_0_6px] shadow-warning/50",
  down: "bg-destructive shadow-[0_0_6px] shadow-destructive/50",
};

export function FooterStatusBar() {
  const { systemServices, buildVersion, deploymentEnv } = useDashboardStore();

  return (
    <div className="rounded-xl border border-border/40 bg-gradient-to-r from-card/90 via-card/95 to-card/90 px-4 py-3 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
          {Object.entries(systemServices).map(([key, service]) => (
            <div key={key} className="flex items-center gap-1.5">
              <span className={cn("h-2 w-2 rounded-full", statusColors[service.status])} />
              <span className="text-[10px] text-muted-foreground">{serviceLabels[key] || key}</span>
              <span className="text-[9px] text-muted-foreground/50">{service.latency}ms</span>
            </div>
          ))}
        </div>

        <div className="flex items-center gap-x-4 gap-y-1">
          <div className="flex items-center gap-1.5">
            <GitBranch className="h-3 w-3 text-muted-foreground" />
            <span className="text-[10px] text-muted-foreground">{buildVersion}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <Cloud className="h-3 w-3 text-muted-foreground" />
            <span className="text-[10px] text-muted-foreground capitalize">{deploymentEnv}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="flex h-1.5 w-1.5 rounded-full bg-success animate-pulse" />
            <span className="text-[10px] text-success font-medium">All Systems Operational</span>
          </div>
        </div>
      </div>
    </div>
  );
}
