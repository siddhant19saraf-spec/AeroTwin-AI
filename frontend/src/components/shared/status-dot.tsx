import { cn } from "@/lib/utils";

type DotStatus = "critical" | "high" | "medium" | "low" | "inactive" | "active";

interface StatusDotProps {
  status: DotStatus;
  className?: string;
}

const statusClasses: Record<DotStatus, string> = {
  critical: "bg-destructive animate-pulse",
  high: "bg-warning",
  medium: "bg-chart-3",
  low: "bg-success",
  inactive: "bg-muted-foreground",
  active: "bg-success",
};

export function StatusDot({ status, className }: StatusDotProps) {
  return (
    <span
      className={cn(
        "inline-block h-2 w-2 rounded-full",
        statusClasses[status],
        className,
      )}
      aria-label={`Status: ${status}`}
    />
  );
}
