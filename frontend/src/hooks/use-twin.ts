"use client";

import * as React from "react";

import { twinService } from "@/services/twin-service";
import type { TwinState, HealthSnapshot, RiskAssessment, VersionSummary, TwinDiffResponse } from "@/services/twin-service";

interface TwinStateData {
  twin: TwinState | null;
  health: HealthSnapshot | null;
  risk: RiskAssessment | null;
  timeline: TimelineEntry[];
  timelineTotal: number;
  versions: VersionSummary[];
  comparison: TwinDiffResponse | null;
  loading: boolean;
  syncing: boolean;
  error: string | null;
  wsConnected: boolean;
}

interface TimelineEntry {
  id: string;
  event_type: string;
  timestamp: string;
  description: string;
  severity: string | null;
  actor: string | null;
  details: Record<string, unknown> | null;
  version: number | null;
}

export function useTwin(towerId: string) {
  const [state, setState] = React.useState<TwinStateData>({
    twin: null,
    health: null,
    risk: null,
    timeline: [],
    timelineTotal: 0,
    versions: [],
    comparison: null,
    loading: true,
    syncing: false,
    error: null,
    wsConnected: false,
  });

  const wsRef = React.useRef<WebSocket | null>(null);

  const fetchAll = React.useCallback(async () => {
    try {
      const [twin, health, risk, timelineResp, versionsResp] = await Promise.all([
        twinService.getTwinState(towerId).catch(() => null),
        twinService.getHealth(towerId).catch(() => null),
        twinService.getRisk(towerId).catch(() => null),
        twinService.getTimeline(towerId).catch(() => null),
        twinService.getVersions(towerId).catch(() => null),
      ]);

      setState((s) => ({
        ...s,
        twin,
        health,
        risk,
        timeline: timelineResp?.entries ?? [],
        timelineTotal: timelineResp?.total ?? 0,
        versions: versionsResp?.versions ?? [],
        loading: false,
        error: null,
      }));
    } catch (err) {
      setState((s) => ({ ...s, loading: false, error: err instanceof Error ? err.message : "Failed to load twin data" }));
    }
  }, [towerId]);

  // Connect WebSocket
  React.useEffect(() => {
    if (!towerId || typeof window === "undefined") return;

    const ws = twinService.createWebSocket(towerId);
    wsRef.current = ws;

    ws.onopen = () => setState((s) => ({ ...s, wsConnected: true }));
    ws.onclose = () => setState((s) => ({ ...s, wsConnected: false }));
    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.event_type === "twin_synced" || msg.event_type === "twin_updated") {
          fetchAll();
        }
      } catch {
        // ignore parse errors
      }
    };

    return () => {
      ws.close();
    };
  }, [towerId, fetchAll]);

  React.useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const sync = React.useCallback(async () => {
    setState((s) => ({ ...s, syncing: true }));
    try {
      const result = await twinService.syncTwin(towerId);
      await fetchAll();
      return result;
    } catch (err) {
      setState((s) => ({ ...s, error: err instanceof Error ? err.message : "Sync failed" }));
      return null;
    } finally {
      setState((s) => ({ ...s, syncing: false }));
    }
  }, [towerId, fetchAll]);

  const compareVersions = React.useCallback(
    async (fromVersion: number, toVersion: number) => {
      try {
        const result = await twinService.compareVersions(towerId, fromVersion, toVersion);
        setState((s) => ({ ...s, comparison: result }));
        return result;
      } catch {
        return null;
      }
    },
    [towerId],
  );

  return {
    ...state,
    sync,
    compareVersions,
    refresh: fetchAll,
  };
}
