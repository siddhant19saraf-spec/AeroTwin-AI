"use client";

import * as React from "react";

import { droneService } from "@/services/drone-service";
import type { DroneInfo, MissionStatus, PreFlightCheckResult } from "@/types/drone";

interface DroneState {
  info: DroneInfo | null;
  connected: boolean;
  missionStatus: MissionStatus | null;
  preFlightResult: PreFlightCheckResult | null;
  loading: boolean;
  error: string | null;
}

export function useDrone(pollInterval = 2000) {
  const [state, setState] = React.useState<DroneState>({
    info: null,
    connected: false,
    missionStatus: null,
    preFlightResult: null,
    loading: true,
    error: null,
  });

  const [connecting, setConnecting] = React.useState(false);
  const [actionLoading, setActionLoading] = React.useState<string | null>(null);

  const fetchStatus = React.useCallback(async () => {
    try {
      const [info, connected] = await Promise.all([
        droneService.getInfo().catch(() => null),
        droneService.isConnected().catch(() => ({ connected: false })),
      ]);
      setState((s) => ({
        ...s,
        info,
        connected: connected.connected,
        loading: false,
        error: null,
      }));
    } catch {
      setState((s) => ({ ...s, loading: false }));
    }
  }, []);

  React.useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, pollInterval);
    return () => clearInterval(interval);
  }, [fetchStatus, pollInterval]);

  const connect = React.useCallback(async (connectionString?: string) => {
    setConnecting(true);
    try {
      const result = await droneService.connect(connectionString);
      if (result.success) {
        setState((s) => ({ ...s, info: result.drone, connected: true, error: null }));
      }
      return result.success;
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Connection failed";
      setState((s) => ({ ...s, error: msg }));
      return false;
    } finally {
      setConnecting(false);
    }
  }, []);

  const disconnect = React.useCallback(async () => {
    try {
      await droneService.disconnect();
      setState((s) => ({ ...s, connected: false, info: null }));
    } catch { /* ignore */ }
  }, []);

  const sendAction = React.useCallback(async (action: string) => {
    setActionLoading(action);
    try {
      const result = await droneService.sendAction(action as never);
      return result.success;
    } catch {
      return false;
    } finally {
      setActionLoading(null);
    }
  }, []);

  const runPreFlightCheck = React.useCallback(async (plan?: never) => {
    try {
      const result = await droneService.preFlightCheck(plan);
      setState((s) => ({ ...s, preFlightResult: result }));
      return result;
    } catch {
      return null;
    }
  }, []);

  return {
    ...state,
    connecting,
    actionLoading,
    connect,
    disconnect,
    sendAction,
    runPreFlightCheck,
    refresh: fetchStatus,
  };
}
