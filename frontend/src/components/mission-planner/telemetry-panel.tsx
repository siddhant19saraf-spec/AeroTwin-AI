"use client";

import { Activity, Gauge, Compass, Battery, Wifi, Thermometer, Navigation, ArrowUp, Satellite, Radar } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { cn } from "@/lib/utils";
import type { TelemetryPacket } from "@/types/drone";

interface TelemetryPanelProps {
  telemetry: TelemetryPacket | null;
  connected: boolean;
}

function TelemetryRow({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: string; color?: string }) {
  return (
    <div className="flex items-center justify-between rounded-md bg-muted/20 px-2 py-1.5">
      <div className="flex items-center gap-1.5">
        <span className={cn("text-muted-foreground", color)}>{icon}</span>
        <span className="text-[10px] text-muted-foreground">{label}</span>
      </div>
      <span className={cn("text-[10px] font-medium", color)}>{value}</span>
    </div>
  );
}

export const TelemetryPanel = React.memo(function TelemetryPanel({ telemetry, connected }: TelemetryPanelProps) {
  if (!telemetry) {
    return (
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-primary" />
            <CardTitle className="text-base">Live Telemetry</CardTitle>
          </div>
          <span className="flex h-1.5 w-1.5 rounded-full bg-muted" />
        </CardHeader>
        <CardContent>
          <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
            <Radar className="mb-2 h-6 w-6 opacity-30" />
            <p className="text-xs">Waiting for telemetry...</p>
            <p className="text-[10px] text-muted-foreground/60">Connect to a drone to begin</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Activity className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">Live Telemetry</CardTitle>
        </div>
        <div className="flex items-center gap-2">
          <span className={cn("flex h-1.5 w-1.5 rounded-full", connected ? "bg-success animate-pulse" : "bg-destructive")} />
          <span className="text-[10px] text-muted-foreground">{connected ? "Streaming" : "Disconnected"}</span>
        </div>
      </CardHeader>
      <CardContent className="space-y-1.5">
        <div className="grid grid-cols-2 gap-1.5">
          <TelemetryRow icon={<Navigation className="h-3 w-3" />} label="Lat" value={telemetry.latitude.toFixed(6)} />
          <TelemetryRow icon={<Navigation className="h-3 w-3" />} label="Lng" value={telemetry.longitude.toFixed(6)} />
        </div>
        <TelemetryRow icon={<ArrowUp className="h-3 w-3" />} label="Altitude (rel)" value={`${telemetry.relative_altitude.toFixed(1)} m`} />
        <TelemetryRow icon={<Gauge className="h-3 w-3" />} label="Ground Speed" value={`${telemetry.ground_speed.toFixed(1)} m/s`} />
        <TelemetryRow icon={<Compass className="h-3 w-3" />} label="Heading" value={`${telemetry.heading.toFixed(0)}°`} />
        <TelemetryRow
          icon={<Battery className="h-3 w-3" />}
          label="Battery"
          value={`${telemetry.battery_percent.toFixed(0)}% (${telemetry.battery_voltage.toFixed(1)}V)`}
          color={telemetry.battery_percent > 20 ? "text-success" : "text-destructive"}
        />
        <TelemetryRow icon={<Satellite className="h-3 w-3" />} label="GPS" value={`${telemetry.gps_fix}D · ${telemetry.satellite_count} sats`} />
        <TelemetryRow icon={<Wifi className="h-3 w-3" />} label="Signal" value={`${telemetry.signal_strength.toFixed(0)}%`} />
        <TelemetryRow icon={<Radar className="h-3 w-3" />} label="Mission" value={`${telemetry.mission_progress.toFixed(0)}%`} />
        <TelemetryRow icon={<Thermometer className="h-3 w-3" />} label="CPU Temp" value={`${telemetry.cpu_temperature.toFixed(0)}°C`} />
        <TelemetryRow icon={<Activity className="h-3 w-3" />} label="Flight Mode" value={telemetry.flight_mode || "N/A"} />
        <TelemetryRow
          icon={<Gauge className="h-3 w-3" />}
          label="Roll / Pitch"
          value={`${telemetry.roll.toFixed(1)}° / ${telemetry.pitch.toFixed(1)}°`}
        />
      </CardContent>
    </Card>
  );
});
