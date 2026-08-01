"use client";

import { Bell, AlertTriangle, Info, CheckCircle2, X, AlertCircle } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { cn } from "@/lib/utils";
import { useDashboardStore } from "@/stores/dashboard-store";

const typeStyles = {
  critical: { icon: AlertCircle, color: "text-destructive", bg: "bg-destructive/10", border: "border-destructive/20" },
  warning: { icon: AlertTriangle, color: "text-warning", bg: "bg-warning/10", border: "border-warning/20" },
  info: { icon: Info, color: "text-primary", bg: "bg-primary/10", border: "border-primary/20" },
  success: { icon: CheckCircle2, color: "text-success", bg: "bg-success/10", border: "border-success/20" },
};

export function NotificationCenter() {
  const { notifications, unreadNotifications, markNotificationRead } = useDashboardStore();

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Bell className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">Notifications</CardTitle>
        </div>
        <div className="flex items-center gap-2">
          {unreadNotifications > 0 && (
            <span className="flex h-5 min-w-[20px] items-center justify-center rounded-full bg-destructive px-1.5 text-[10px] font-bold text-destructive-foreground">{unreadNotifications} new</span>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-2">
        {notifications.map((n) => {
          const style = typeStyles[n.type];
          const Icon = style.icon;
          return (
            <div
              key={n.id}
              className={cn(
                "flex items-start gap-3 rounded-lg border p-3 transition-all duration-200",
                !n.read && "bg-muted/30",
                style.border,
              )}
            >
              <div className={cn("flex h-7 w-7 shrink-0 items-center justify-center rounded-full", style.bg)}>
                <Icon className={cn("h-3.5 w-3.5", style.color)} />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold">{n.title}</span>
                  <span className="shrink-0 text-[9px] text-muted-foreground">{n.timestamp}</span>
                </div>
                <p className="text-[11px] text-muted-foreground">{n.message}</p>
              </div>
              {!n.read && (
                <button
                  onClick={() => markNotificationRead(n.id)}
                  className="shrink-0 rounded p-1 text-muted-foreground/50 transition-colors hover:bg-muted hover:text-foreground"
                >
                  <X className="h-3 w-3" />
                </button>
              )}
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
