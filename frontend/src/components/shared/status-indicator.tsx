"use client";

import * as React from "react";

import { cn } from "@/lib/utils";

interface StatusIndicatorProps {
  status: "idle" | "running" | "completed" | "error" | "thinking" | "operational" | "degraded" | "maintenance" | "healthy" | "attention" | "critical" | "active" | "success" | "warning" | "info";
  size?: "sm" | "md" | "lg";
  label?: string;
  showLabel?: boolean;
  animate?: boolean;
  className?: string;
}

const statusColors: Record<string, string> = {
  idle: "bg-muted-foreground",
  running: "bg-blue-500",
  completed: "bg-success",
  error: "bg-destructive",
  thinking: "bg-chart-3 animate-thinking",
  operational: "bg-success",
  degraded: "bg-warning",
  maintenance: "bg-chart-3",
  healthy: "bg-success",
  attention: "bg-warning",
  critical: "bg-destructive",
  active: "bg-success",
  success: "bg-success",
  warning: "bg-warning",
  info: "bg-primary",
};

const sizeClasses: Record<string, string> = {
  sm: "h-1.5 w-1.5",
  md: "h-2.5 w-2.5",
  lg: "h-3.5 w-3.5",
};

const pulseStatuses = new Set(["running", "thinking", "active", "warning", "degraded"]);

export function StatusIndicator({ status, size = "md", label, showLabel = true, animate = true, className }: StatusIndicatorProps) {
  const color = statusColors[status] || "bg-muted-foreground";
  const sz = sizeClasses[size];

  return (
    <span className={cn("inline-flex items-center gap-1.5", className)}>
      <span className="relative inline-flex">
        <span className={cn("inline-block rounded-full", sz, color, animate && pulseStatuses.has(status) && "animate-pulse")} />
        {(status === "running" || status === "active") && (
          <span className={cn("absolute inset-0 inline-block rounded-full", sz, color, "animate-ping-slow")} />
        )}
      </span>
      {showLabel && label && (
        <span className="text-xs font-medium text-muted-foreground">{label}</span>
      )}
    </span>
  );
}
