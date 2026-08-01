import { cn } from "@/lib/utils";
import type { Severity, MissionStatus, InspectionStatus, TowerStatus } from "@/types";

type StatusType = Severity | MissionStatus | InspectionStatus | TowerStatus | string;

const statusStyles: Record<string, { pill: string; dot: string }> = {
  active: { pill: "bg-success/10 text-success", dot: "bg-success" },
  inactive: { pill: "bg-muted text-muted-foreground", dot: "bg-muted-foreground/40" },
  decommissioned: { pill: "bg-destructive/10 text-destructive", dot: "bg-destructive" },
  under_maintenance: { pill: "bg-warning/10 text-warning-foreground", dot: "bg-warning" },
  draft: { pill: "bg-muted text-muted-foreground", dot: "bg-muted-foreground/40" },
  scheduled: { pill: "bg-primary/10 text-primary", dot: "bg-primary" },
  in_progress: { pill: "bg-warning/10 text-warning-foreground", dot: "bg-warning animate-pulse" },
  completed: { pill: "bg-success/10 text-success", dot: "bg-success" },
  failed: { pill: "bg-destructive/10 text-destructive", dot: "bg-destructive" },
  cancelled: { pill: "bg-muted text-muted-foreground", dot: "bg-muted-foreground/40" },
  pending: { pill: "bg-muted text-muted-foreground", dot: "bg-muted-foreground/40" },
  processing: { pill: "bg-primary/10 text-primary", dot: "bg-primary animate-pulse" },
  review_required: { pill: "bg-warning/10 text-warning-foreground", dot: "bg-warning" },
  low: { pill: "bg-success/10 text-success", dot: "bg-success" },
  medium: { pill: "bg-warning/10 text-warning-foreground", dot: "bg-warning" },
  high: { pill: "bg-warning/10 text-warning-foreground", dot: "bg-warning" },
  critical: { pill: "bg-destructive/10 text-destructive", dot: "bg-destructive animate-pulse" },
  open: { pill: "bg-primary/10 text-primary", dot: "bg-primary" },
  acknowledged: { pill: "bg-warning/10 text-warning-foreground", dot: "bg-warning" },
  resolved: { pill: "bg-success/10 text-success", dot: "bg-success" },
  false_positive: { pill: "bg-muted text-muted-foreground", dot: "bg-muted-foreground/40" },
};

const fallbackStyle = { pill: "bg-muted text-muted-foreground", dot: "bg-muted-foreground/40" };

interface StatusBadgeProps {
  status: StatusType;
  className?: string;
  showDot?: boolean;
}

export function StatusBadge({ status, className, showDot = true }: StatusBadgeProps) {
  const style = statusStyles[status] ?? fallbackStyle;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium",
        style.pill,
        className,
      )}
    >
      {showDot && <span className={cn("h-1.5 w-1.5 rounded-full", style.dot)} aria-hidden />}
      {status.replace(/_/g, " ")}
    </span>
  );
}
