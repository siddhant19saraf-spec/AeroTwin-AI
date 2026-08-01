"use client";

/**
 * AeroTwin AI — Security Events Hook
 *
 * Surfaces real security events from /api/v1/audit/security-events
 * (auditor/admin only). Non-auditor roles receive 403 and are handled
 * silently so the hook can be mounted unconditionally.
 */

import { useQuery } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";

export interface SecurityEvent {
  id: string;
  event_type: string;
  severity: string;
  actor: string;
  actor_type: string;
  resource: string | null;
  resource_id: string | null;
  details: Record<string, unknown> | null;
  ip_address: string | null;
  timestamp: string;
}

const ALERT_SEVERITIES = new Set(["critical", "warning"]);

export function useSecurityEvents(minutes = 60) {
  return useQuery({
    queryKey: ["security-events", minutes],
    queryFn: async (): Promise<SecurityEvent[]> => {
      try {
        const { data } = await apiClient.get<SecurityEvent[]>("/audit/security-events", {
          params: { minutes },
        });
        return Array.isArray(data) ? data : [];
      } catch {
        return [];
      }
    },
    refetchInterval: 60000,
    staleTime: 30000,
  });
}

export function useSecurityAlerts(minutes = 60): SecurityEvent[] {
  const { data } = useSecurityEvents(minutes);
  return (data ?? []).filter((event) => ALERT_SEVERITIES.has(event.severity));
}

export function useSecurityAlertCount(minutes = 60): number {
  const { data } = useSecurityEvents(minutes);
  return (
    data?.filter((event) => ALERT_SEVERITIES.has(event.severity)).length ?? 0
  );
}
