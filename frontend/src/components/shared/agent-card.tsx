"use client";

import * as React from "react";

import { cn } from "@/lib/utils";

import { StatusDot } from "./status-dot";

type AgentStatus = "idle" | "running" | "completed" | "error";

interface AgentCardProps {
  name: string;
  status: AgentStatus;
  description?: string;
  outputKey?: string;
  model?: string;
  tools?: string[];
  icon?: React.ReactNode;
  className?: string;
}

const statusConfig: Record<AgentStatus, { label: string; dot: "active" | "inactive" | "critical"; pulse: string }> = {
  idle: { label: "Idle", dot: "inactive", pulse: "" },
  running: { label: "Running", dot: "active", pulse: "animate-agent-pulse" },
  completed: { label: "Completed", dot: "active", pulse: "" },
  error: { label: "Error", dot: "critical", pulse: "animate-pulse" },
};

export function AgentCard({ name, status, description, outputKey, model, tools, icon, className }: AgentCardProps) {
  const config = statusConfig[status];

  return (
    <div className={cn("glass-card group p-4 transition-all duration-300 hover:shadow-lg", config.pulse && "animate-border-glow", className)}>
      <div className="flex items-start gap-3">
        {icon && (
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
            {icon}
          </div>
        )}
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <h4 className="truncate text-sm font-semibold">{name}</h4>
            <StatusDot status={config.dot} />
          </div>
          {description && (
            <p className="mt-0.5 text-xs text-muted-foreground">{description}</p>
          )}
        </div>
        <span className={cn(
          "shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium",
          status === "running" && "bg-primary/10 text-primary",
          status === "completed" && "bg-success/10 text-success",
          status === "error" && "bg-destructive/10 text-destructive",
          status === "idle" && "bg-muted text-muted-foreground",
        )}>
          {config.label}
        </span>
      </div>

      <div className="mt-3 space-y-2">
        {model && (
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <span className="font-medium">Model:</span>
            <span className="truncate font-mono">{model}</span>
          </div>
        )}
        {outputKey && (
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <span className="font-medium">Output:</span>
            <code className="truncate rounded bg-muted/50 px-1 py-0.5 font-mono text-[10px]">{outputKey}</code>
          </div>
        )}
        {tools && tools.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {tools.map((tool) => (
              <span
                key={tool}
                className="inline-flex items-center rounded-full bg-muted/50 px-2 py-0.5 text-[10px] font-medium text-muted-foreground"
              >
                {tool}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
