"use client";

import * as React from "react";

import { cn } from "@/lib/utils";
import { formatNumber } from "@/lib/utils";

interface KpiCardProps {
  title: string;
  value: string | number;
  description?: string;
  icon: React.ReactNode;
  trend?: { value: number; label: string; isUp?: boolean };
  variant?: "default" | "success" | "warning" | "danger";
  className?: string;
  loading?: boolean;
}

const variantStyles: Record<string, { circle: string; text: string }> = {
  default: { circle: "bg-primary/10 text-primary", text: "text-primary" },
  success: { circle: "bg-success/10 text-success", text: "text-success" },
  warning: { circle: "bg-warning/10 text-warning-foreground", text: "text-warning-foreground" },
  danger: { circle: "bg-destructive/10 text-destructive", text: "text-destructive" },
};

function AnimatedCounter({ value }: { value: number }) {
  const [display, setDisplay] = React.useState(0);
  const ref = React.useRef<HTMLSpanElement>(null);

  React.useEffect(() => {
    let start = 0;
    const end = value;
    const duration = 800;
    const startTime = performance.now();

    function animate(currentTime: number) {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      start = Math.floor(eased * end);
      setDisplay(start);
      if (progress < 1) requestAnimationFrame(animate);
    }

    requestAnimationFrame(animate);
  }, [value]);

  return <span ref={ref}>{formatNumber(display)}</span>;
}

export function KpiCard({
  title,
  value,
  description,
  icon,
  trend,
  variant = "default",
  className,
  loading = false,
}: KpiCardProps) {
  const styles = variantStyles[variant];

  if (loading) {
    return (
      <div className={cn("kpi-card", className)}>
        <div className="animate-shimmer space-y-3">
          <div className="flex items-center justify-between">
            <div className="h-4 w-24 rounded-full bg-secondary" />
            <div className="h-10 w-10 rounded-full bg-secondary" />
          </div>
          <div className="h-8 w-20 rounded-full bg-secondary" />
          <div className="h-3 w-32 rounded-full bg-secondary" />
        </div>
      </div>
    );
  }

  const numericValue = typeof value === "string" ? parseFloat(value.replace(/[^0-9.-]/g, "")) : value;
  const isNumeric = typeof numericValue === "number" && !isNaN(numericValue);

  return (
    <div className={cn("kpi-card", className)}>
      <div className="flex items-start justify-between">
        <span className="metric-label">{title}</span>
        <div className={cn("flex h-10 w-10 items-center justify-center rounded-full", styles.circle)}>
          {icon}
        </div>
      </div>

      <div className="mt-2 animate-count-up">
        <span className="metric-value">
          {isNumeric ? <AnimatedCounter value={numericValue} /> : value}
        </span>
      </div>

      {trend && (
        <div className="mt-1 flex items-center gap-1.5">
          <span
            className={cn(
              "inline-flex items-center text-xs font-medium",
              trend.isUp ? "text-success" : "text-destructive",
            )}
          >
            {trend.isUp ? (
              <svg className="mr-0.5 h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <path d="M18 15l-6-6-6 6" />
              </svg>
            ) : (
              <svg className="mr-0.5 h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <path d="M6 9l6 6 6-6" />
              </svg>
            )}
            {Math.abs(trend.value)}%
          </span>
          <span className="text-xs text-muted-foreground">{trend.label}</span>
        </div>
      )}

      {description && !trend && (
        <p className="mt-1 text-xs text-muted-foreground">{description}</p>
      )}
    </div>
  );
}
