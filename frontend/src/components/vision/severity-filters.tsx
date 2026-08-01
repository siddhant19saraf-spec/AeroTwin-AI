"use client";

import * as React from "react";

import { cn } from "@/lib/utils";

const SEVERITY_LABELS: Record<string, string> = {
  all: "All",
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
  normal: "Normal",
};

const SEVERITY_COLORS: Record<string, string> = {
  all: "bg-primary text-primary-foreground hover:bg-primary/90",
  critical: "bg-red-500 text-white hover:bg-red-600",
  high: "bg-orange-500 text-white hover:bg-orange-600",
  medium: "bg-yellow-500 text-white hover:bg-yellow-600",
  low: "bg-green-500 text-white hover:bg-green-600",
  normal: "bg-gray-400 text-white hover:bg-gray-500",
};

const SEVERITY_OUTLINES: Record<string, string> = {
  all: "border-primary text-primary",
  critical: "border-red-500 text-red-500",
  high: "border-orange-500 text-orange-500",
  medium: "border-yellow-500 text-yellow-500",
  low: "border-green-500 text-green-500",
  normal: "border-gray-400 text-gray-400",
};

interface SeverityFiltersProps {
  severity: Record<string, number>;
  active: string;
  onChange: (severity: string) => void;
}

export function SeverityFilters({ severity, active, onChange }: SeverityFiltersProps) {
  const keys = ["all", "critical", "high", "medium", "low"];

  return (
    <div className="flex flex-wrap gap-1.5">
      {keys.map((key) => {
        const count = key === "all"
          ? Object.values(severity).reduce((a, b) => a + b, 0)
          : severity[key] || 0;
        const isActive = active === key;

        return (
          <button
            key={key}
            onClick={() => onChange(key)}
            className={cn(
              "flex items-center gap-1 rounded-full px-2.5 py-1 text-[10px] font-medium transition-colors",
              isActive
                ? SEVERITY_COLORS[key] || "bg-primary text-primary-foreground"
                : "border border-border/30 bg-background text-muted-foreground hover:bg-muted/50",
              isActive ? "" : SEVERITY_OUTLINES[key] || ""
            )}
          >
            {SEVERITY_LABELS[key] || key}
            {count > 0 && (
              <span className={cn(
                "ml-0.5 rounded-full px-1 text-[8px]",
                isActive ? "bg-white/20" : "bg-muted/50"
              )}>
                {count}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}
