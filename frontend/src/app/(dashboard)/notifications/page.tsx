"use client";

import { formatDistanceToNow } from "date-fns";
import {
  Bell,
  CheckCheck,
  CheckCircle2,
  AlertTriangle,
  FileText,
  ShieldAlert,
  Cpu,
  UserPlus,
  Activity,
  X,
} from "lucide-react";
import { useState, useMemo } from "react";

import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useNotificationStore } from "@/stores/notification-store";
import type { Notification, NotificationType } from "@/types";

const iconMap: Record<NotificationType, React.ReactNode> = {
  mission_complete: <CheckCircle2 className="h-5 w-5 text-success" />,
  defect_found: <AlertTriangle className="h-5 w-5 text-destructive" />,
  report_ready: <FileText className="h-5 w-5 text-primary" />,
  prediction_alert: <Activity className="h-5 w-5 text-warning" />,
  compliance_violation: <ShieldAlert className="h-5 w-5 text-destructive" />,
  system_alert: <Cpu className="h-5 w-5 text-warning" />,
  invitation: <UserPlus className="h-5 w-5 text-primary" />,
};

const MOCK_NOTIFICATIONS: Notification[] = [
  { id: "n1", user_id: "u1", type: "mission_complete", title: "Mission Complete", message: "Inspection mission T-042 completed successfully.", data: null, is_read: false, created_at: new Date(Date.now() - 60000).toISOString() },
  { id: "n2", user_id: "u1", type: "defect_found", title: "Critical Defect Detected", message: "Structural crack detected on Tower A12 during inspection.", data: null, is_read: false, created_at: new Date(Date.now() - 300000).toISOString() },
  { id: "n3", user_id: "u1", type: "report_ready", title: "Weekly Report Ready", message: "Fleet weekly summary report is available for download.", data: null, is_read: true, created_at: new Date(Date.now() - 3600000).toISOString() },
  { id: "n4", user_id: "u1", type: "prediction_alert", title: "Maintenance Alert", message: "Tower B07 shows elevated risk score of 87 for structural failure.", data: null, is_read: false, created_at: new Date(Date.now() - 7200000).toISOString() },
  { id: "n5", user_id: "u1", type: "compliance_violation", title: "Compliance Violation", message: "Tower C19 overdue for mandatory inspection by 14 days.", data: null, is_read: false, created_at: new Date(Date.now() - 14400000).toISOString() },
  { id: "n6", user_id: "u1", type: "system_alert", title: "System Alert", message: "Digital Twin sync failed for Tower D03. Manual intervention required.", data: null, is_read: true, created_at: new Date(Date.now() - 28800000).toISOString() },
  { id: "n7", user_id: "u1", type: "invitation", title: "Team Invitation", message: "You have been added to the Safety Compliance review team.", data: null, is_read: true, created_at: new Date(Date.now() - 43200000).toISOString() },
  { id: "n8", user_id: "u1", type: "mission_complete", title: "Batch Processing Complete", message: "AI Vision finished processing 47 inspection images.", data: null, is_read: false, created_at: new Date(Date.now() - 86400000).toISOString() },
  { id: "n9", user_id: "u1", type: "defect_found", title: "Defect Acknowledged", message: "Corrosion defect on Tower E05 has been acknowledged by engineer.", data: null, is_read: true, created_at: new Date(Date.now() - 172800000).toISOString() },
  { id: "n10", user_id: "u1", type: "report_ready", title: "Monthly Compliance Report", message: "Monthly compliance report for June 2026 is generated.", data: null, is_read: false, created_at: new Date(Date.now() - 259200000).toISOString() },
  { id: "n11", user_id: "u1", type: "prediction_alert", title: "Fleet Risk Update", message: "Overall fleet risk score has increased to 42 (moderate).", data: null, is_read: false, created_at: new Date(Date.now() - 345600000).toISOString() },
  { id: "n12", user_id: "u1", type: "system_alert", title: "API Rate Limit Warning", message: "API rate limit at 85% for the predictive maintenance endpoint.", data: null, is_read: true, created_at: new Date(Date.now() - 432000000).toISOString() },
  { id: "n13", user_id: "u1", type: "compliance_violation", title: "Regulatory Update", message: "New FAA compliance requirements effective next quarter.", data: null, is_read: false, created_at: new Date(Date.now() - 518400000).toISOString() },
  { id: "n14", user_id: "u1", type: "mission_complete", title: "Scheduled Inspection Done", message: "Routine inspection of Tower F11 completed with no critical defects.", data: null, is_read: true, created_at: new Date(Date.now() - 604800000).toISOString() },
  { id: "n15", user_id: "u1", type: "defect_found", title: "Multiple Defects Found", message: "Tower G08 has 12 new defects requiring review.", data: null, is_read: false, created_at: new Date(Date.now() - 691200000).toISOString() },
  { id: "n16", user_id: "u1", type: "invitation", title: "Cross-team Review Request", message: "Engineering team requests review of Tower H02 inspection results.", data: null, is_read: true, created_at: new Date(Date.now() - 777600000).toISOString() },
  { id: "n17", user_id: "u1", type: "prediction_alert", title: "RUL Warning", message: "Component 'Anchor Bolts' on Tower I15 has less than 30 days RUL.", data: null, is_read: false, created_at: new Date(Date.now() - 864000000).toISOString() },
  { id: "n18", user_id: "u1", type: "system_alert", title: "Storage Warning", message: "Inspection image storage is at 78% capacity.", data: null, is_read: true, created_at: new Date(Date.now() - 950400000).toISOString() },
  { id: "n19", user_id: "u1", type: "report_ready", title: "Executive Summary Ready", message: "Q2 2026 executive summary report is ready for distribution.", data: null, is_read: false, created_at: new Date(Date.now() - 1036800000).toISOString() },
  { id: "n20", user_id: "u1", type: "mission_complete", title: "Drone Returned", message: "Drone DJI-M300 has returned to base after mission T-089.", data: null, is_read: true, created_at: new Date(Date.now() - 1123200000).toISOString() },
];

type Tab = "all" | "unread" | "alerts" | "updates";

export default function NotificationsPage() {
  const [activeTab, setActiveTab] = useState<Tab>("all");
  const [notifications, setNotifications] = useState<Notification[]>(MOCK_NOTIFICATIONS);
  const store = useNotificationStore();

  const filtered = useMemo(() => {
    switch (activeTab) {
      case "unread":
        return notifications.filter((n) => !n.is_read);
      case "alerts":
        return notifications.filter((n) => ["defect_found", "prediction_alert", "compliance_violation", "system_alert"].includes(n.type));
      case "updates":
        return notifications.filter((n) => ["mission_complete", "report_ready", "invitation"].includes(n.type));
      default:
        return notifications;
    }
  }, [notifications, activeTab]);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const handleMarkRead = (id: string) => {
    setNotifications((prev) => prev.map((n) => n.id === id ? { ...n, is_read: true } : n));
    store.markRead(id);
  };

  const handleMarkAllRead = () => {
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    store.markAllRead();
  };

  const tabs: { key: Tab; label: string; count?: number }[] = [
    { key: "all", label: "All", count: notifications.length },
    { key: "unread", label: "Unread", count: unreadCount },
    { key: "alerts", label: "Alerts" },
    { key: "updates", label: "Updates" },
  ];

  return (
    <div className="page-container space-y-6 p-6">
      <PageHeader
        title="Notifications"
        actions={
          <Button variant="outline" onClick={handleMarkAllRead} disabled={unreadCount === 0}>
            <CheckCheck className="mr-2 h-4 w-4" />
            Mark All Read
          </Button>
        }
      />

      <div className="glass-card p-1 inline-flex rounded-lg">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={cn(
              "flex items-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition-colors",
              activeTab === tab.key
                ? "bg-primary text-primary-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground",
            )}
          >
            {tab.label}
            {tab.count !== undefined && (
              <span className={cn(
                "inline-flex items-center justify-center rounded-full px-2 py-0.5 text-[10px] font-semibold",
                activeTab === tab.key
                  ? "bg-primary-foreground/20 text-primary-foreground"
                  : "bg-muted text-muted-foreground",
              )}>
                {tab.count}
              </span>
            )}
          </button>
        ))}
      </div>

      <div className="space-y-2">
        {filtered.length === 0 ? (
          <div className="flex flex-col items-center justify-center rounded-lg border border-dashed p-12 text-sm text-muted-foreground">
            <Bell className="mb-2 h-8 w-8" />
            No notifications
          </div>
        ) : (
          filtered.map((notification) => (
            <div
              key={notification.id}
              onClick={() => !notification.is_read && handleMarkRead(notification.id)}
              className={cn(
                "glass-card flex items-start gap-4 p-4 transition-colors cursor-pointer",
                !notification.is_read && "border-l-2 border-l-primary bg-primary/5",
                notification.is_read && "opacity-70",
              )}
            >
              <div className="mt-0.5 shrink-0">
                {iconMap[notification.type] || <Bell className="h-5 w-5 text-muted-foreground" />}
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-start justify-between gap-2">
                  <h4 className={cn("text-sm", !notification.is_read && "font-semibold")}>{notification.title}</h4>
                  <time className="shrink-0 text-[10px] text-muted-foreground">
                    {formatDistanceToNow(new Date(notification.created_at), { addSuffix: true })}
                  </time>
                </div>
                <p className="mt-0.5 text-xs text-muted-foreground">{notification.message}</p>
              </div>
              {!notification.is_read && (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    handleMarkRead(notification.id);
                  }}
                  className="shrink-0 rounded-full p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
