import { cn, formatDate } from "@/lib/utils";

interface TimelineEvent {
  id: string;
  timestamp: string;
  title: string;
  description?: string;
  type?: "success" | "warning" | "error" | "info";
  actor?: string;
}

interface TimelineProps {
  events: TimelineEvent[];
  className?: string;
}

const dotColors: Record<string, string> = {
  success: "bg-success shadow-[0_0_8px] shadow-success/50",
  warning: "bg-warning shadow-[0_0_8px] shadow-warning/50",
  error: "bg-destructive shadow-[0_0_8px] shadow-destructive/50",
  info: "bg-primary shadow-[0_0_8px] shadow-primary/50",
};

export function Timeline({ events, className }: TimelineProps) {
  if (!events || events.length === 0) {
    return (
      <div className={cn("flex items-center justify-center rounded-lg border border-dashed p-6 text-sm text-muted-foreground", className)}>
        No timeline events
      </div>
    );
  }

  return (
    <div className={cn("space-y-0", className)}>
      {events.map((event, index) => {
        const dotColor = dotColors[event.type ?? "info"];
        const isLast = index === events.length - 1;

        return (
          <div key={event.id} className="relative flex gap-4 pb-6 last:pb-0">
            <div className="flex flex-col items-center">
              <div className={cn("z-10 h-2.5 w-2.5 rounded-full", dotColor)} />
              {!isLast && (
                <div className="mt-0.5 h-full w-px bg-border" />
              )}
            </div>
            <div className="flex-1 pb-2">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium">{event.title}</span>
                {event.actor && (
                  <span className="text-xs text-muted-foreground">by {event.actor}</span>
                )}
              </div>
              {event.description && (
                <p className="mt-0.5 text-xs text-muted-foreground">{event.description}</p>
              )}
              <time className="mt-1 block text-[10px] text-muted-foreground/60">
                {formatDate(event.timestamp)}
              </time>
            </div>
          </div>
        );
      })}
    </div>
  );
}
