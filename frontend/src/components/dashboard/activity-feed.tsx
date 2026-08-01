"use client";

import { Radio, Activity, AlertTriangle, CheckCircle2, Info, Search, RefreshCw } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { cn } from "@/lib/utils";
import { useDashboardStore } from "@/stores/dashboard-store";

const severityConfig = {
  info: { icon: Info, color: "text-primary", bg: "bg-primary/10", dot: "bg-primary" },
  success: { icon: CheckCircle2, color: "text-success", bg: "bg-success/10", dot: "bg-success" },
  warning: { icon: AlertTriangle, color: "text-warning", bg: "bg-warning/10", dot: "bg-warning" },
  error: { icon: AlertTriangle, color: "text-destructive", bg: "bg-destructive/10", dot: "bg-destructive" },
};

const severityColors: Record<string, string> = {
  info: "bg-primary/10 text-primary",
  success: "bg-success/10 text-success",
  warning: "bg-warning/10 text-warning",
  error: "bg-destructive/10 text-destructive",
};

function ActivityItem({ activity, index }: { activity: { id: string; timestamp: string; agent: string; message: string; severity: string; tower?: string; status?: string }; index: number }) {
  const config = severityConfig[activity.severity as keyof typeof severityConfig] || severityConfig.info;
  const Icon = config.icon;

  return (
    <div
      className={cn(
        "flex gap-3 rounded-lg p-2.5 transition-all duration-300 hover:bg-muted/20",
        "animate-slide-up",
      )}
      style={{ animationDelay: `${index * 50}ms`, animationFillMode: "backwards" }}
    >
      <div className="relative flex flex-col items-center">
        <div className={cn("flex h-6 w-6 items-center justify-center rounded-full", config.bg)}>
          <Icon className={cn("h-3 w-3", config.color)} />
        </div>
        {index < 24 && <div className="mt-1 h-full w-px bg-border/40" />}
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-medium text-muted-foreground">{activity.timestamp}</span>
          <span className="text-[10px] font-semibold text-foreground/80">{activity.agent}</span>
          {activity.tower && (
            <span className="rounded-sm bg-muted px-1 py-0.5 text-[8px] font-medium text-muted-foreground">{activity.tower}</span>
          )}
        </div>
        <p className="text-xs leading-relaxed text-foreground/70">{activity.message}</p>
      </div>
    </div>
  );
}

export function ActivityFeed() {
  const activities = useDashboardStore((s) => s.activities);
  const containerRef = React.useRef<HTMLDivElement>(null);
  const [search, setSearch] = React.useState("");
  const [severityFilter, setSeverityFilter] = React.useState<string | null>(null);
  const [autoScroll, setAutoScroll] = React.useState(true);

  React.useEffect(() => {
    if (autoScroll && containerRef.current) {
      containerRef.current.scrollTop = 0;
    }
  }, [activities.length, autoScroll]);

  const filtered = activities.filter((a) => {
    if (severityFilter && a.severity !== severityFilter) return false;
    if (search) {
      const q = search.toLowerCase();
      return a.message.toLowerCase().includes(q) || a.agent.toLowerCase().includes(q) || (a.tower || "").toLowerCase().includes(q);
    }
    return true;
  });

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Radio className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">Live Activity Timeline</CardTitle>
        </div>
        <div className="flex items-center gap-2">
          <span className="flex h-1.5 w-1.5 rounded-full bg-success animate-pulse" />
          <span className="text-[10px] text-muted-foreground">Live</span>
          <span className="ml-1 rounded-full bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground">{activities.length} events</span>
        </div>
      </CardHeader>
      <div className="border-b border-border/30 px-4 pb-2">
        <div className="flex items-center gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-2 top-1/2 h-3 w-3 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              placeholder="Search events..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="h-7 w-full rounded-md border border-border/30 bg-muted/30 pl-6 pr-2 text-[11px] text-foreground outline-none placeholder:text-muted-foreground/50 focus:border-primary/50"
            />
          </div>
          <div className="flex items-center gap-1">
            {["info", "success", "warning", "error"].map((sev) => (
              <button
                key={sev}
                onClick={() => setSeverityFilter(severityFilter === sev ? null : sev)}
                className={cn(
                  "rounded px-1.5 py-0.5 text-[9px] font-medium transition-colors",
                  severityFilter === sev ? severityColors[sev] : "text-muted-foreground hover:bg-muted"
                )}
              >
                {sev}
              </button>
            ))}
          </div>
          <button
            onClick={() => setAutoScroll(!autoScroll)}
            className={cn("rounded p-1 transition-colors", autoScroll ? "text-primary" : "text-muted-foreground hover:text-foreground")}
            title="Auto-scroll"
          >
            <RefreshCw className={cn("h-3 w-3", autoScroll && "animate-spin")} style={{ animationDuration: "3s" }} />
          </button>
        </div>
      </div>
      <CardContent className="p-0">
        <div ref={containerRef} className="max-h-[500px] overflow-y-auto scrollbar-thin px-4 pb-4">
          {filtered.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
              <Activity className="mb-2 h-6 w-6 opacity-30" />
              <p className="text-xs">No matching events</p>
            </div>
          ) : (
            filtered.map((activity, i) => (
              <ActivityItem key={activity.id} activity={activity} index={i} />
            ))
          )}
        </div>
      </CardContent>
    </Card>
  );
}
