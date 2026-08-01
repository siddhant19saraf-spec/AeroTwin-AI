"use client";

import { Plug, PlugZap, Battery, Satellite } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { StatusIndicator } from "@/components/shared/status-indicator";
import { cn } from "@/lib/utils";
import type { DroneInfo } from "@/types/drone";

interface DroneConnectionProps {
  info: DroneInfo | null;
  connected: boolean;
  connecting: boolean;
  onConnect: (connectionString?: string) => Promise<boolean>;
  onDisconnect: () => Promise<void>;
}

export function DroneConnectionPanel({ info, connected, connecting, onConnect, onDisconnect }: DroneConnectionProps) {
  const [connStr, setConnStr] = React.useState("udp://:14540");

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          {connected ? <PlugZap className="h-4 w-4 text-success" /> : <Plug className="h-4 w-4 text-muted-foreground" />}
          <CardTitle className="text-base">Drone Connection</CardTitle>
        </div>
        <StatusIndicator status={connected ? "active" : "idle"} size="sm" />
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex gap-2">
          <input
            type="text"
            value={connStr}
            onChange={(e) => setConnStr(e.target.value)}
            placeholder="udp://:14540"
            className="h-8 flex-1 rounded-md border border-border/30 bg-muted/30 px-2 text-[11px] text-foreground outline-none focus:border-primary/50"
          />
          {!connected ? (
            <button
              onClick={() => onConnect(connStr)}
              disabled={connecting}
              className="h-8 rounded-md bg-primary px-3 text-[11px] font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
            >
              {connecting ? "Connecting..." : "Connect"}
            </button>
          ) : (
            <button
              onClick={onDisconnect}
              className="h-8 rounded-md bg-destructive/10 px-3 text-[11px] font-medium text-destructive hover:bg-destructive/20"
            >
              Disconnect
            </button>
          )}
        </div>

        {info && (
          <div className="space-y-2 rounded-lg border border-border/30 bg-muted/20 p-3">
            <div className="flex items-center justify-between">
              <span className="text-[10px] text-muted-foreground">Status</span>
              <span className={cn("text-[10px] font-medium", connected ? "text-success" : "text-destructive")}>
                {connected ? "Connected" : "Disconnected"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[10px] text-muted-foreground">Battery</span>
              <div className="flex items-center gap-1">
                <Battery className={cn("h-3 w-3", info.battery > 20 ? "text-success" : "text-destructive")} />
                <span className={cn("text-[10px] font-medium", info.battery > 20 ? "text-success" : "text-destructive")}>
                  {info.battery.toFixed(0)}%
                </span>
              </div>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[10px] text-muted-foreground">Flight Mode</span>
              <span className="text-[10px] font-medium">{info.flight_mode || "N/A"}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[10px] text-muted-foreground">GPS</span>
              <div className="flex items-center gap-1">
                <Satellite className={cn("h-3 w-3", info.gps_fix >= 3 ? "text-success" : "text-warning")} />
                <span className="text-[10px] font-medium">{info.gps_fix}D ({info.satellite_count} sats)</span>
              </div>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[10px] text-muted-foreground">Armed</span>
              <span className={cn("text-[10px] font-medium", info.armed ? "text-destructive" : "text-muted-foreground")}>
                {info.armed ? "ARMED" : "Safe"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[10px] text-muted-foreground">Model</span>
              <span className="text-[10px] font-medium">{info.model || "N/A"}</span>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
