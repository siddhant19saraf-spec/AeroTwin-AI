"use client";

import { Lightbulb, TrendingUp, TrendingDown, AlertTriangle, Info } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { cn } from "@/lib/utils";
import { useDashboardStore } from "@/stores/dashboard-store";

const insightStyles = {
  positive: { icon: TrendingUp, color: "text-success", bg: "bg-success/10", border: "border-success/20" },
  negative: { icon: TrendingDown, color: "text-destructive", bg: "bg-destructive/10", border: "border-destructive/20" },
  info: { icon: Info, color: "text-primary", bg: "bg-primary/10", border: "border-primary/20" },
  warning: { icon: AlertTriangle, color: "text-warning", bg: "bg-warning/10", border: "border-warning/20" },
};

export function ExecutiveInsights() {
  const insights = useDashboardStore((s) => s.insights);

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Lightbulb className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">Executive AI Insights</CardTitle>
        </div>
        <span className="rounded-full bg-primary/10 px-2 py-0.5 text-[10px] font-medium text-primary">{insights.length} insights</span>
      </CardHeader>
      <CardContent className="space-y-2.5">
        {insights.map((insight) => {
          const style = insightStyles[insight.type];
          const Icon = style.icon;
          return (
            <div
              key={insight.id}
              className={cn("flex items-start gap-3 rounded-lg border p-3 transition-all duration-200 hover:bg-muted/20", style.border)}
            >
              <div className={cn("flex h-7 w-7 shrink-0 items-center justify-center rounded-full", style.bg)}>
                <Icon className={cn("h-3.5 w-3.5", style.color)} />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-xs leading-relaxed text-foreground/80">{insight.message}</p>
                {insight.metric && (
                  <div className="mt-1 flex items-center gap-2">
                    <span className="text-[10px] font-medium text-muted-foreground">{insight.metric}</span>
                    <span className={cn("text-[10px] font-semibold", style.color)}>{insight.value}</span>
                    {insight.trend && insight.trend !== "stable" && (
                      insight.trend === "up" ? <TrendingUp className="h-3 w-3 text-success" /> : <TrendingDown className="h-3 w-3 text-destructive" />
                    )}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
