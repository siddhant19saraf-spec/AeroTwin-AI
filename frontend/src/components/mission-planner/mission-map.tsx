"use client";

import { Map, MapPin, Crosshair, Drone, Route } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { cn } from "@/lib/utils";
import type { Waypoint, TelemetryPacket } from "@/types/drone";

interface MissionMapProps {
  waypoints: Waypoint[];
  telemetry: TelemetryPacket | null;
  selectedWaypoint: number | null;
  onSelectWaypoint: (index: number | null) => void;
  onAddWaypoint: (lat: number, lng: number) => void;
  readOnly?: boolean;
}

export const MissionMap = React.memo(function MissionMap({
  waypoints, telemetry, selectedWaypoint, onSelectWaypoint, onAddWaypoint, readOnly,
}: MissionMapProps) {
  const mapRef = React.useRef<HTMLDivElement>(null);

  const defaultLat = telemetry?.latitude || 40.7128;
  const defaultLng = telemetry?.longitude || -74.006;

  const cols = 12;

  const dronePos = React.useMemo(() => {
    if (!telemetry) return null;
    return {
      left: `${((telemetry.longitude - (-74.02)) / 0.04) * 100}%`,
      top: `${((40.76 - telemetry.latitude) / 0.05) * 100}%`,
    };
  }, [telemetry]);

  const waypointPositions = React.useMemo(
    () =>
      waypoints.map((wp) => ({
        left: `${((wp.longitude - (-74.02)) / 0.04) * 100}%`,
        top: `${((40.76 - wp.latitude) / 0.05) * 100}%`,
      })),
    [waypoints],
  );

  const pathPoints = React.useMemo(
    () =>
      waypoints
        .map((wp) => {
          const x = ((wp.longitude - (-74.02)) / 0.04) * 100;
          const y = ((40.76 - wp.latitude) / 0.05) * 100;
          return `${x}%,${y}%`;
        })
        .join(" "),
    [waypoints],
  );

  return (
    <Card className="h-full">
      <CardHeader>
        <div className="flex items-center gap-2">
          <Map className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">Mission Map</CardTitle>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1">
            <div className="h-2 w-2 rounded-full bg-primary" />
            <span className="text-[9px] text-muted-foreground">Waypoint</span>
          </div>
          <div className="flex items-center gap-1">
            <Drone className="h-3 w-3 text-success" />
            <span className="text-[9px] text-muted-foreground">Drone</span>
          </div>
          <span className="rounded-sm bg-muted px-1 py-0.5 text-[9px] text-muted-foreground">{waypoints.length} WP</span>
        </div>
      </CardHeader>
      <CardContent className="p-0">
        <div
          ref={mapRef}
          className="relative h-[500px] overflow-hidden rounded-xl border border-border/30 bg-gradient-to-b from-card/50 to-muted/30"
        >
          <div className="absolute inset-0 opacity-[0.03]" style={{ backgroundImage: "radial-gradient(circle at 1px 1px, hsl(var(--foreground)) 1px, transparent 0)", backgroundSize: "30px 30px" }} />

          <div className="absolute left-3 top-3 z-10 flex items-center gap-1.5 rounded-full border border-border/30 bg-background/80 px-2 py-1 text-[9px] text-muted-foreground backdrop-blur-sm">
            <Crosshair className="h-2.5 w-2.5" />
            <span>{telemetry ? `${defaultLat.toFixed(4)}, ${defaultLng.toFixed(4)}` : "No GPS"}</span>
          </div>

          {/* Grid background */}
          <div className="grid h-full w-full" style={{ gridTemplateColumns: `repeat(${cols}, 1fr)` }}>
            {Array.from({ length: cols * 8 }).map((_, i) => (
              <div key={i} className="border-r border-b border-border/10" />
            ))}
          </div>

          {/* Drone position */}
          {telemetry && dronePos && (
            <div className="absolute" style={dronePos}>
              <div className="relative">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-success/20 animate-pulse">
                  <div className="flex h-5 w-5 items-center justify-center rounded-full bg-success shadow-lg shadow-success/50">
                    <Drone className="h-3 w-3 text-white" />
                  </div>
                </div>
                <div className="absolute -bottom-1 left-1/2 -translate-x-1/2 translate-y-full">
                  <span className="whitespace-nowrap rounded bg-background/80 px-1 py-0.5 text-[8px] font-medium text-foreground backdrop-blur-sm">
                    {telemetry.relative_altitude.toFixed(0)}m · {telemetry.ground_speed.toFixed(0)}m/s
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Waypoints */}
          {waypoints.map((wp, i) => {
            const pos = waypointPositions[i] || { left: "0%", top: "0%" };
            return (
              <div
                key={i}
                className="absolute z-10 cursor-pointer transition-transform hover:scale-110"
                style={pos}
                onClick={() => onSelectWaypoint(selectedWaypoint === i ? null : i)}
              >
                <div className={cn(
                  "flex h-6 w-6 items-center justify-center rounded-full border-2 text-[8px] font-bold text-white shadow-md transition-all",
                  selectedWaypoint === i
                    ? "border-primary bg-primary scale-125"
                    : wp.camera_trigger
                      ? "border-chart-3 bg-chart-3"
                      : "border-muted-foreground bg-muted-foreground"
                )}>
                  {i + 1}
                </div>
                {selectedWaypoint === i && (
                  <div className="absolute left-1/2 top-full mt-1 w-28 -translate-x-1/2 rounded-lg border border-border/30 bg-card p-1.5 shadow-xl z-20">
                    <p className="text-[8px] font-medium">WP-{String(i + 1).padStart(3, "0")}</p>
                    <p className="text-[7px] text-muted-foreground">
                      {wp.latitude.toFixed(4)}, {wp.longitude.toFixed(4)}
                    </p>
                    <p className="text-[7px] text-muted-foreground">Alt: {wp.altitude_m}m · Spd: {wp.speed_m_s}m/s</p>
                  </div>
                )}
              </div>
            );
          })}

          {/* Path between waypoints */}
          {waypoints.length > 1 && (
            <svg className="absolute inset-0 h-full w-full pointer-events-none" style={{ zIndex: 0 }}>
              <polyline
                points={pathPoints}
                fill="none"
                stroke="hsl(var(--primary) / 0.4)"
                strokeWidth="2"
                strokeDasharray="6 3"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          )}

          {/* Click to add waypoint */}
          {!readOnly && (
            <div
              className="absolute inset-0 z-5 cursor-crosshair"
              onClick={(e) => {
                if (!mapRef.current) return;
                const rect = mapRef.current.getBoundingClientRect();
                const x = (e.clientX - rect.left) / rect.width;
                const y = (e.clientY - rect.top) / rect.height;
                const lat = 40.76 - y * 0.05;
                const lng = -74.02 + x * 0.04;
                onAddWaypoint(lat, lng);
              }}
            />
          )}

          {/* Legend */}
          <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between rounded-lg border border-border/30 bg-background/80 px-3 py-1.5 backdrop-blur-sm">
            <div className="flex items-center gap-2">
              <Route className="h-3 w-3 text-muted-foreground" />
              <span className="text-[9px] text-muted-foreground">{waypoints.length} waypoints</span>
            </div>
            <div className="flex items-center gap-2">
              <MapPin className="h-3 w-3 text-muted-foreground" />
              <span className="text-[9px] text-muted-foreground">
                {defaultLat.toFixed(4)}, {defaultLng.toFixed(4)}
              </span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
});
