"use client";

import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";

interface TimelineEvent {
  event_type: string;
  description: string;
  occurred_at: string;
}

interface InspectionTimelineProps {
  events: TimelineEvent[];
}

const EVENT_ICONS: Record<string, string> = {
  upload: "📤",
  validation: "✅",
  preprocessing: "🔧",
  inference: "🧠",
  annotation: "🎨",
  completed: "✅",
  failed: "❌",
};

const EVENT_COLORS: Record<string, string> = {
  upload: "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400",
  validation: "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400",
  preprocessing: "bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400",
  inference: "bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400",
  annotation: "bg-indigo-100 text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-400",
  completed: "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400",
  failed: "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400",
};

export function InspectionTimeline({ events }: InspectionTimelineProps) {
  if (events.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">Inspection Timeline</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center py-6 text-muted-foreground">
            <p className="text-xs">No timeline events</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-sm">Inspection Timeline</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="relative space-y-0">
          <div className="absolute left-3.5 top-0 h-full w-px bg-border" />
          {events.map((event, i) => (
            <div key={i} className="relative flex items-start gap-3 pb-4 last:pb-0">
              <div className={`relative z-10 flex h-7 w-7 items-center justify-center rounded-full text-[10px] ${EVENT_COLORS[event.event_type] || "bg-muted text-muted-foreground"}`}>
                {EVENT_ICONS[event.event_type] || "•"}
              </div>
              <div className="flex-1 pt-0.5">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-medium capitalize">{event.event_type.replace(/_/g, " ")}</span>
                  <span className="text-[9px] text-muted-foreground">
                    {new Date(event.occurred_at).toLocaleTimeString()}
                  </span>
                </div>
                <p className="text-[10px] text-muted-foreground">{event.description}</p>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
