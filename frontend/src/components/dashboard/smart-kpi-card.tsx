"use client";

import { TrendingUp, TrendingDown, Clock } from "lucide-react";
import * as React from "react";

import { AnimatedCounter } from "@/components/shared/animated-counter";
import { cn } from "@/lib/utils";

interface SparklineData {
  value: number;
  label?: string;
}

interface SmartKpiCardProps {
  title: string;
  value: string | number;
  icon: React.ReactNode;
  variant?: "default" | "success" | "warning" | "danger";
  trend?: { value: number; label: string; isUp?: boolean };
  sparkline?: SparklineData[];
  forecast?: { value: number; label: string };
  confidence?: number;
  lastUpdated?: string;
  subtitle?: string;
  className?: string;
}

const variantStyles: Record<string, { circle: string; text: string; border: string; gradient: string }> = {
  default: { circle: "bg-primary/10 text-primary", text: "text-primary", border: "border-primary/20", gradient: "from-primary/5" },
  success: { circle: "bg-success/10 text-success", text: "text-success", border: "border-success/20", gradient: "from-success/5" },
  warning: { circle: "bg-warning/10 text-warning-foreground", text: "text-warning-foreground", border: "border-warning/20", gradient: "from-warning/5" },
  danger: { circle: "bg-destructive/10 text-destructive", text: "text-destructive", border: "border-destructive/20", gradient: "from-destructive/5" },
};

function MiniSparkline({ data, color }: { data: SparklineData[]; color: string }) {
  if (!data || data.length < 2) return null;
  const max = Math.max(...data.map((d) => d.value));
  const min = Math.min(...data.map((d) => d.value));
  const range = max - min || 1;
  const width = 80;
  const height = 28;
  const points = data.map((d, i) => `${(i / (data.length - 1)) * width},${height - ((d.value - min) / range) * height}`).join(" ");
  const areaPoints = `0,${height} ${points} ${width},${height}`;

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} className="shrink-0">
      <defs>
        <linearGradient id={`grad-spark-${color}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="currentColor" stopOpacity="0.15" />
          <stop offset="100%" stopColor="currentColor" stopOpacity="0.02" />
        </linearGradient>
      </defs>
      <polygon points={areaPoints} fill={`url(#grad-spark-${color})`} opacity="0.6" />
      <polyline points={points} fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" opacity="0.7" />
    </svg>
  );
}

export function SmartKpiCard({ title, value, icon, variant = "default", trend, sparkline, forecast, confidence, lastUpdated, subtitle, className }: SmartKpiCardProps) {
  const styles = variantStyles[variant];

  const numericValue = typeof value === "string" ? parseFloat(value.replace(/[^0-9.-]/g, "")) : value;
  const isNumeric = typeof numericValue === "number" && !isNaN(numericValue);

  return (
    <div className={cn(
      "group relative overflow-hidden rounded-3xl border border-border bg-card p-5 shadow-sm transition-all duration-200 hover:shadow-md hover:-translate-y-1",
      className,
    )}>
      {/* Accent corner */}
      <div className={cn("absolute right-0 top-0 h-24 w-24 rounded-bl-[4rem] opacity-[0.04] transition-opacity group-hover:opacity-[0.08]", styles.gradient, "bg-gradient-to-br")} />

      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">{title}</span>
            {confidence !== undefined && (
              <span className="rounded-full bg-secondary px-2 py-0.5 text-[9px] font-medium text-muted-foreground">{confidence}% conf</span>
            )}
          </div>
          <div className="flex items-baseline gap-1.5">
            <span className={cn("text-3xl font-bold tracking-tight tabular-nums", styles.text)}>
              {isNumeric ? <AnimatedCounter value={numericValue} /> : value}
            </span>
            {subtitle && <span className="text-xs text-muted-foreground">{subtitle}</span>}
          </div>
        </div>
        <div className={cn("flex h-10 w-10 items-center justify-center rounded-full", styles.circle)}>
          {icon}
        </div>
      </div>

      <div className="mt-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          {trend && (
            <div className="flex items-center gap-1">
              {trend.isUp ? (
                <TrendingUp className="h-3.5 w-3.5 text-success" />
              ) : (
                <TrendingDown className="h-3.5 w-3.5 text-destructive" />
              )}
              <span className={cn("text-xs font-medium", trend.isUp ? "text-success" : "text-destructive")}>
                {Math.abs(trend.value)}%
              </span>
              <span className="text-[10px] text-muted-foreground">{trend.label}</span>
            </div>
          )}
          {forecast && (
            <div className="hidden items-center gap-1 sm:flex">
              <span className="text-[10px] text-muted-foreground">→</span>
              <span className="text-xs font-medium text-chart-5">{forecast.value}</span>
              <span className="text-[10px] text-muted-foreground">{forecast.label}</span>
            </div>
          )}
        </div>

        {sparkline && sparkline.length >= 2 && (
          <div className={cn("shrink-0", styles.text)}>
            <MiniSparkline data={sparkline} color={variant} />
          </div>
        )}
      </div>

      {lastUpdated && (
        <div className="mt-2 flex items-center gap-1 text-[9px] text-muted-foreground/60">
          <Clock className="h-2.5 w-2.5" />
          <span>Updated {lastUpdated}</span>
        </div>
      )}
    </div>
  );
}
