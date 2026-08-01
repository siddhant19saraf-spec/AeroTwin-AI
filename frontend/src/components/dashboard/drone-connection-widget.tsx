"use client";

import { Battery, Wifi, Navigation, Crosshair, Activity, Satellite, Gauge, AlertTriangle, RefreshCw, PlugZap, Plug } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { StatusIndicator } from "@/components/shared/status-indicator";
import { useDrone } from "@/hooks/use-drone";
import { useTelemetry } from "@/hooks/use-telemetry";
import { cn } from "@/lib/utils";

export function DroneConnectionWidget() {
  const { telemetry, connected: wsConnected } = useTelemetry("default", true);
  const { info, connected, connect, disconnect, loading } = useDrone();
  const [autoConnect] = React.useState(false);

  React.useEffect(() => {
    if (autoConnect && !connected && !loading) {
      connect();
    }
  }, [autoConnect, connected, loading, connect]);

  const isLive = wsConnected && connected;

  return (
    <Card className={cn(isLive ? "border-success/30" : "border-border/30")}>
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <div className="flex items-center gap-2">
          {isLive ? <PlugZap className="h-4 w-4 text-success" /> : <Plug className="h-4 w-4 text-muted-foreground" />}
          <CardTitle className="text-sm font-medium">Drone Connection</CardTitle>
        </div>
        <div className="flex items-center gap-2">
          <StatusIndicator status={isLive ? "active" : "idle"} size="sm" />
          <button
            onClick={() => connected ? disconnect() : connect()}
            className="rounded-md px-2 py-1 text-[10px] font-medium transition-colors"
            style={{ background: connected ? "rgba(239,68,68,0.15)" : "rgba(34,197,94,0.15)", color: connected ? "rgb(239,68,68)" : "rgb(34,197,94)" }}
          >
            {loading ? "..." : connected ? "Disconnect" : "Connect"}
          </button>
        </div>
      </CardHeader>
      <CardContent>
        {!connected ? (
          <div className="flex flex-col items-center justify-center py-4 text-center">
            <Plug className="mb-2 h-8 w-8 text-muted-foreground/50" />
            <p className="text-[11px] text-muted-foreground">No drone connected</p>
            <p className="mt-1 text-[10px] text-muted-foreground/60">Click Connect to link a drone</p>
          </div>
        ) : !telemetry ? (
          <div className="flex items-center justify-center py-4">
            <RefreshCw className="h-4 w-4 animate-spin text-muted-foreground" />
            <span className="ml-2 text-[11px] text-muted-foreground">Waiting for telemetry...</span>
          </div>
        ) : (
          <div className="grid grid-cols-3 gap-x-3 gap-y-2">
            <StatItem icon={<Battery className="h-3 w-3" />} label="Battery" value={`${telemetry.battery_percent?.toFixed(0) ?? "?"}%`} color={telemetry.battery_percent != null && telemetry.battery_percent < 20 ? "text-destructive" : "text-success"} />
            <StatItem icon={<Satellite className="h-3 w-3" />} label="GPS" value={`${telemetry.gps_fix ?? "?"}/${telemetry.satellite_count ?? "?"}`} color={telemetry.gps_fix != null && telemetry.gps_fix >= 3 ? "text-success" : "text-warning"} />
            <StatItem icon={<Navigation className="h-3 w-3" />} label="Alt" value={`${telemetry.relative_altitude?.toFixed(0) ?? "?"}m`} />
            <StatItem icon={<Gauge className="h-3 w-3" />} label="Speed" value={`${telemetry.ground_speed?.toFixed(1) ?? "?"}m/s`} />
            <StatItem icon={<Activity className="h-3 w-3" />} label="Heading" value={`${telemetry.heading?.toFixed(0) ?? "?"}°`} />
            <StatItem icon={<Crosshair className="h-3 w-3" />} label="Mode" value={telemetry.flight_mode ?? "?"} />

            <div className="col-span-3 mt-1 rounded-md bg-muted/20 p-1.5">
              <div className="flex items-center justify-between text-[10px] text-muted-foreground">
                <span>{telemetry.latitude?.toFixed(4) ?? "?"}, {telemetry.longitude?.toFixed(4) ?? "?"}</span>
                <span className="flex items-center gap-1">
                  <Wifi className="h-3 w-3" />
                  {info?.signal_strength?.toFixed(0) ?? "?"}%
                </span>
              </div>
            </div>

            {info?.health?.warnings != null && info.health.warnings.length > 0 && (
              <div className="col-span-3 mt-1 space-y-0.5">
                {info.health.warnings.map((w: string, i: number) => (
                  <div key={i} className="flex items-center gap-1 text-[10px] text-warning">
                    <AlertTriangle className="h-3 w-3 shrink-0" />
                    <span>{w}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function StatItem({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: string; color?: string }) {
  return (
    <div className="flex flex-col gap-0.5">
      <div className="flex items-center gap-1 text-[10px] text-muted-foreground">
        {icon}
        <span>{label}</span>
      </div>
      <span className={cn("text-xs font-medium tabular-nums", color ?? "text-foreground")}>{value}</span>
    </div>
  );
}
