import { TrendingUp, TrendingDown } from "lucide-react";

import { cn } from "@/lib/utils";

interface MetricTileProps {
  label: string;
  value: string | number;
  subtitle?: string;
  icon?: React.ReactNode;
  trend?: number;
  className?: string;
}

export function MetricTile({ label, value, subtitle, icon, trend, className }: MetricTileProps) {
  return (
    <div className={cn("glass-card flex items-start gap-3 p-4", className)}>
      {icon && (
        <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
          {icon}
        </div>
      )}
      <div className="min-w-0 flex-1">
        <span className="text-xs font-medium text-muted-foreground">{label}</span>
        <div className="mt-0.5 flex items-baseline gap-2">
          <span className="text-lg font-bold tracking-tight">{value}</span>
          {trend !== undefined && (
            <span
              className={cn(
                "inline-flex items-center text-xs font-medium",
                trend >= 0 ? "text-success" : "text-destructive",
              )}
            >
              {trend >= 0 ? (
                <TrendingUp className="mr-0.5 h-3 w-3" />
              ) : (
                <TrendingDown className="mr-0.5 h-3 w-3" />
              )}
              {Math.abs(trend)}%
            </span>
          )}
        </div>
        {subtitle && <p className="mt-0.5 truncate text-xs text-muted-foreground">{subtitle}</p>}
      </div>
    </div>
  );
}
