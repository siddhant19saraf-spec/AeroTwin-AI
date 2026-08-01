"use client";

import { Bot, Brain, Activity, Zap, AlertCircle, CheckCircle2, Bell } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { StatusIndicator } from "@/components/shared/status-indicator";
import { cn } from "@/lib/utils";
import { useDashboardStore } from "@/stores/dashboard-store";

const agentIcons: Record<string, React.ReactNode> = {
  weather: <CloudIcon />,
  mission: <CompassIcon />,
  vision: <CameraIcon />,
  twin: <LayersIcon />,
  predict: <TrendUpIcon />,
  safety: <ShieldIcon />,
  report: <FileTextIcon />,
  notif: <Bell className="h-4 w-4" />,
};

function CloudIcon() { return <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z" /></svg>; }
function CompassIcon() { return <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88" /></svg>; }
function CameraIcon() { return <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2Z"/><circle cx="12" cy="13" r="4"/></svg>; }
function LayersIcon() { return <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polygon points="12 2 22 8.5 12 15 2 8.5"/><polyline points="2 15.5 12 22 22 15.5"/></svg>; }
function TrendUpIcon() { return <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>; }
function ShieldIcon() { return <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>; }
function FileTextIcon() { return <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>; }

function AgentProgress({ value }: { value: number }) {
  return (
    <div className="h-1 w-full overflow-hidden rounded-full bg-muted">
      <div
        className={cn("h-full rounded-full transition-all duration-500 ease-out", value >= 100 ? "bg-success" : value > 50 ? "bg-primary" : value > 0 ? "bg-chart-3" : "bg-muted")}
        style={{ width: `${value}%` }}
      />
    </div>
  );
}

export function LiveAgentsPanel() {
  const agents = useDashboardStore((s) => s.agents);

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Brain className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">AI Agent Center</CardTitle>
        </div>
        <div className="flex items-center gap-1.5">
          <StatusIndicator status="running" size="sm" />
          <span className="text-[10px] text-muted-foreground">{agents.filter((a) => a.status === "running").length} active</span>
          <span className="ml-1 rounded-full bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground">{agents.length} agents</span>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {agents.map((agent) => (
          <div
            key={agent.id}
            className={cn(
              "rounded-lg border border-border/30 p-3 transition-all duration-300",
              agent.status === "running" && "border-primary/30 bg-primary/[0.02]",
              agent.status === "completed" && "border-success/30",
              agent.status === "error" && "border-destructive/30",
            )}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <div className={cn(
                  "flex h-7 w-7 items-center justify-center rounded-full",
                  agent.status === "running" ? "bg-primary/10 text-primary" :
                  agent.status === "completed" ? "bg-success/10 text-success" :
                  agent.status === "error" ? "bg-destructive/10 text-destructive" :
                  "bg-muted text-muted-foreground"
                )}>
                  {agent.status === "completed" ? <CheckCircle2 className="h-3.5 w-3.5" /> :
                   agent.status === "error" ? <AlertCircle className="h-3.5 w-3.5" /> :
                   agentIcons[agent.id] || <Bot className="h-3.5 w-3.5" />}
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5">
                    <span className="text-xs font-semibold">{agent.name}</span>
                    <StatusIndicator status={agent.status} size="sm" showLabel={false} />
                  </div>
                  <p className="truncate text-[10px] text-muted-foreground">{agent.currentTask}</p>
                </div>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                {agent.status === "running" && (
                  <>
                    <div className="flex items-center gap-1 text-[10px] text-muted-foreground">
                      <Zap className="h-2.5 w-2.5" />
                      <span>{agent.progress}%</span>
                    </div>
                    <div className="flex items-center gap-1 text-[10px] text-muted-foreground">
                      <Activity className="h-2.5 w-2.5" />
                      <span>{agent.latency}ms</span>
                    </div>
                  </>
                )}
                {(agent.status === "completed" || agent.status === "idle") && agent.executionTime > 0 && (
                  <span className="flex items-center gap-1 text-[10px] text-success">
                    <CheckCircle2 className="h-3 w-3" />
                    {agent.executionTime.toFixed(1)}s
                  </span>
                )}
              </div>
            </div>
            {agent.status === "running" && (
              <div className="mt-2">
                <AgentProgress value={agent.progress} />
                <div className="mt-1 flex items-center justify-between text-[9px] text-muted-foreground">
                  <span>Confidence: {agent.confidence}%</span>
                  <span>Model: {agent.model}</span>
                </div>
              </div>
            )}
            {agent.status === "completed" && agent.progress === 100 && (
              <div className="mt-1.5 flex items-center gap-2 text-[9px] text-muted-foreground">
                <span>Confidence: {agent.confidence}%</span>
                <span>Model: {agent.model}</span>
                <span className="ml-auto text-success">✓ Complete</span>
              </div>
            )}
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
