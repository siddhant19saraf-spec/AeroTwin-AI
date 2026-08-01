"use client";

import * as React from "react";

import type { TelemetryPacket } from "@/types/drone";

const WS_BASE = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/api/v1/drones/ws/telemetry";

/**
 * Telemetry hook with render coalescing (Phase D15):
 * packets arriving faster than the display frame rate are collapsed to the
 * latest value instead of triggering a setState per packet. At 10 Hz per
 * drone across a large fleet this prevents a re-render storm in the HUD,
 * mission map, and connection widgets.
 */
export function useTelemetry(droneId = "default", enabled = true) {
  const [telemetry, setTelemetry] = React.useState<TelemetryPacket | null>(null);
  const [connected, setConnected] = React.useState(false);
  const wsRef = React.useRef<WebSocket | null>(null);
  const reconnectRef = React.useRef<number>(0);
  const latestRef = React.useRef<TelemetryPacket | null>(null);
  const rafRef = React.useRef<number>(0);

  const flush = React.useCallback(() => {
    rafRef.current = 0;
    if (latestRef.current !== null) {
      setTelemetry(latestRef.current);
    }
  }, []);

  const handlePacket = React.useCallback(
    (packet: TelemetryPacket) => {
      latestRef.current = packet;
      if (rafRef.current === 0) {
        rafRef.current = requestAnimationFrame(flush);
      }
    },
    [flush],
  );

  const connect = React.useCallback(() => {
    if (!enabled) return;
    try {
      const ws = new WebSocket(`${WS_BASE}?drone_id=${droneId}`);
      ws.onopen = () => {
        setConnected(true);
        reconnectRef.current = 0;
      };
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "drone.telemetry") {
            handlePacket(msg.data as TelemetryPacket);
          }
        } catch { /* ignore parse errors */ }
      };
      ws.onclose = () => {
        setConnected(false);
        const delay = Math.min(1000 * 2 ** reconnectRef.current, 30000);
        reconnectRef.current++;
        setTimeout(connect, delay);
      };
      ws.onerror = () => { ws.close(); };
      wsRef.current = ws;
    } catch { /* ignore */ }
  }, [droneId, enabled, handlePacket]);

  React.useEffect(() => {
    connect();
    return () => {
      if (rafRef.current !== 0) {
        cancelAnimationFrame(rafRef.current);
        rafRef.current = 0;
      }
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connect]);

  const send = React.useCallback((type: string, data?: Record<string, unknown>) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type, data: data || {} }));
    }
  }, []);

  return { telemetry, connected, send };
}
