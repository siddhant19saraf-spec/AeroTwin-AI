"use client";

import { Clock, Activity, Wrench, AlertTriangle, Shield, FileText, RefreshCw } from "lucide-react";

import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/shared/card";
import { Badge } from "@/components/ui/badge";


interface TimelineViewerEntry {
  id: string;
  event_type: string;
  timestamp: string;
  description: string;
  severity: string | null;
  actor: string | null;
  details: Record<string, unknown> | null;
  version: number | null;
}

const eventIcons: Record<string, typeof Clock> = {
  inspection_completed: Activity,
  defect_detected: AlertTriangle,
  maintenance_completed: Wrench,
  maintenance_scheduled: Wrench,
  health_recalculated: RefreshCw,
  risk_recalculated: Shield,
  twin_snapshot_created: FileText,
  twin_rolled_back: RefreshCw,
  manual_update: Clock,
};

const severityColors: Record<string, string> = {
  critical: "bg-destructive/10 text-destructive border-destructive/20",
  high: "bg-warning/10 text-warning border-warning/20",
  medium: "bg-primary/10 text-primary border-primary/20",
  low: "bg-success/10 text-success border-success/20",
  normal: "bg-muted text-muted-foreground border-border/50",
  excellent: "bg-success/10 text-success border-success/20",
  good: "bg-success/5 text-success border-success/20",
  fair: "bg-primary/10 text-primary border-primary/20",
  poor: "bg-warning/10 text-warning border-warning/20",
};

interface TimelineViewerProps {
  entries: TimelineViewerEntry[];
  total: number;
  loading?: boolean;
  onLoadMore?: () => void;
}

export function TimelineViewer({ entries, total, loading, onLoadMore }: TimelineViewerProps) {
  const formatDate = (ts: string) => {
    try {
      return new Date(ts).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return ts;
    }
  };

  if (loading && entries.length === 0) {
    return (
      <Card>
        <CardHeader><CardTitle className="text-sm">Timeline</CardTitle></CardHeader>
        <CardContent><p className="text-sm text-muted-foreground">Loading timeline...</p></CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-sm">Timeline</CardTitle>
            <CardDescription>{total} events recorded</CardDescription>
          </div>
        </div>
      </CardHeader>
      <CardContent className="p-0">
        <div className="max-h-[500px] overflow-y-auto">
          <div className="space-y-0 p-4">
            {entries.length === 0 ? (
              <p className="py-8 text-center text-sm text-muted-foreground">No timeline events yet</p>
            ) : (
              entries.map((entry, i) => {
                const Icon = eventIcons[entry.event_type] || Clock;
                const sevClass = severityColors[entry.severity || ""] || severityColors.normal;
                return (
                  <div key={entry.id} className="relative flex gap-3 pb-4 last:pb-0">
                    <div className="flex flex-col items-center">
                      <div className={`z-10 flex h-7 w-7 items-center justify-center rounded-full ${sevClass}`}>
                        <Icon className="h-3.5 w-3.5" />
                      </div>
                      {i < entries.length - 1 && <div className="mt-0.5 h-full w-px bg-border" />}
                    </div>
                    <div className="flex-1 pb-2">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium capitalize">
                          {entry.event_type.replace(/_/g, " ")}
                        </span>
                        {entry.severity && (
                          <Badge variant="outline" className={`text-[10px] ${sevClass}`}>
                            {entry.severity}
                          </Badge>
                        )}
                        {entry.version && (
                          <Badge variant="outline" className="ml-auto text-[10px]">
                            v{entry.version}
                          </Badge>
                        )}
                      </div>
                      <p className="mt-0.5 text-xs text-muted-foreground">{entry.description}</p>
                      <div className="mt-1 flex items-center gap-2 text-[10px] text-muted-foreground/60">
                        <span>{formatDate(entry.timestamp)}</span>
                        {entry.actor && <span>by {entry.actor}</span>}
                      </div>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
        {total > entries.length && (
          <div className="border-t p-3 text-center">
            <button
              onClick={onLoadMore}
              className="text-xs text-primary hover:underline"
              disabled={loading}
            >
              {loading ? "Loading..." : `Show more (${entries.length}/${total})`}
            </button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
