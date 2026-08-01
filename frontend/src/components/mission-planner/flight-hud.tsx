"use client";

import { Compass, Gauge, ArrowUp, Activity } from "lucide-react";
import * as React from "react";

import { Card, CardContent } from "@/components/shared/card";
import { cn } from "@/lib/utils";
import type { TelemetryPacket } from "@/types/drone";

interface FlightHUDProps {
  telemetry: TelemetryPacket | null;
}

export const FlightHUD = React.memo(function FlightHUD({ telemetry }: FlightHUDProps) {
  if (!telemetry) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-12">
          <p className="text-xs text-muted-foreground">No telemetry data</p>
        </CardContent>
      </Card>
    );
  }

  const heading = telemetry.heading || 0;
  const roll = telemetry.roll || 0;
  const pitch = telemetry.pitch || 0;
  const speed = telemetry.ground_speed || 0;
  const alt = telemetry.relative_altitude || 0;
  const battery = telemetry.battery_percent || 0;
  const progress = telemetry.mission_progress || 0;

  return (
    <Card>
      <CardContent className="p-0">
        <div className="relative overflow-hidden rounded-xl bg-gradient-to-b from-slate-900 to-slate-800 p-4">
          <div className="absolute inset-0 opacity-[0.03]" style={{ backgroundImage: "radial-gradient(circle at 1px 1px, white 1px, transparent 0)", backgroundSize: "20px 20px" }} />

          {/* Artificial Horizon */}
          <div className="relative mb-4 flex items-center justify-center">
            <div className="relative h-32 w-32">
              <svg viewBox="0 0 120 120" className="h-full w-full">
                <circle cx="60" cy="60" r="58" fill="none" stroke="rgba(255,255,255,0.1)" strokeWidth="1" />
                <line x1="20" y1="60" x2="40" y2="60" stroke="rgba(255,255,255,0.4)" strokeWidth="1" />
                <line x1="80" y1="60" x2="100" y2="60" stroke="rgba(255,255,255,0.4)" strokeWidth="1" />
                <line x1="60" y1="20" x2="60" y2="40" stroke="rgba(255,255,255,0.4)" strokeWidth="1" />
                <line x1="60" y1="80" x2="60" y2="100" stroke="rgba(255,255,255,0.4)" strokeWidth="1" />
                <text x="60" y="62" textAnchor="middle" fill="rgba(255,255,255,0.6)" fontSize="9">
                  {heading.toFixed(0)}°
                </text>
                <polygon points="55,10 60,18 65,10" fill="#3b82f6" />
              </svg>
            </div>
            <div className="absolute left-1/2 top-1/2 h-px w-16 -translate-x-1/2 -translate-y-1/2 bg-primary shadow-[0_0_6px] shadow-primary/50" />
          </div>

          <div className="grid grid-cols-2 gap-2">
            <HUDItem icon={<Compass className="h-3 w-3" />} label="HDG" value={`${heading.toFixed(0)}°`} />
            <HUDItem icon={<Gauge className="h-3 w-3" />} label="SPD" value={`${speed.toFixed(1)}`} />
            <HUDItem icon={<ArrowUp className="h-3 w-3" />} label="ALT" value={`${alt.toFixed(0)}m`} />
            <HUDItem icon={<Activity className="h-3 w-3" />} label="BAT" value={`${battery.toFixed(0)}%`} color={battery > 20 ? "text-success" : "text-destructive"} />
            <HUDItem icon={<Activity className="h-3 w-3" />} label="ROL" value={`${roll.toFixed(1)}°`} />
            <HUDItem icon={<Activity className="h-3 w-3" />} label="PIT" value={`${pitch.toFixed(1)}°`} />
          </div>

          {/* Mission progress bar */}
          <div className="mt-3">
            <div className="mb-1 flex items-center justify-between">
              <span className="text-[9px] text-muted-foreground">Mission Progress</span>
              <span className="text-[9px] font-medium text-primary">{progress.toFixed(0)}%</span>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-slate-700">
              <div className="h-full rounded-full bg-primary transition-all duration-500" style={{ width: `${progress}%` }} />
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
});

function HUDItem({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: string; color?: string }) {
  return (
    <div className="flex items-center justify-between rounded bg-slate-800/50 px-2 py-1.5">
      <div className="flex items-center gap-1">
        <span className="text-slate-400">{icon}</span>
        <span className="text-[9px] text-slate-400">{label}</span>
      </div>
      <span className={cn("text-[10px] font-bold text-white tabular-nums", color)}>{value}</span>
    </div>
  );
}
