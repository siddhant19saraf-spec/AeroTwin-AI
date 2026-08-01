"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

import { useNotificationStore } from "@/stores/notification-store";
import type { Notification } from "@/types";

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

export function useNotifications() {
  return useQuery({
    queryKey: ["notifications"],
    queryFn: async (): Promise<Notification[]> => {
      return MOCK_NOTIFICATIONS;
    },
    staleTime: 60000,
  });
}

export function useNotificationCount() {
  const { data: notifications } = useNotifications();
  return notifications?.filter((n) => !n.is_read).length ?? 0;
}

export function useMarkRead() {
  const queryClient = useQueryClient();
  const store = useNotificationStore();

  return useMutation({
    mutationFn: async (id: string) => {
      store.markRead(id);
      return id;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
  });
}

export function useMarkAllRead() {
  const queryClient = useQueryClient();
  const store = useNotificationStore();

  return useMutation({
    mutationFn: async () => {
      store.markAllRead();
      return true;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
  });
}
