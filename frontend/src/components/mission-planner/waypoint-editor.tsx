"use client";

import { MapPin, Plus, Trash2, MoveUp, MoveDown, Camera } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import type { Waypoint } from "@/types/drone";

interface WaypointEditorProps {
  waypoints: Waypoint[];
  onChange: (waypoints: Waypoint[]) => void;
  readOnly?: boolean;
}

export function WaypointEditor({ waypoints, onChange, readOnly }: WaypointEditorProps) {
  const addWaypoint = () => {
    const last = waypoints[waypoints.length - 1];
    onChange([...waypoints, {
      latitude: last ? last.latitude + 0.001 : 40.7128,
      longitude: last ? last.longitude + 0.001 : -74.006,
      altitude_m: 50,
      speed_m_s: 5,
      heading_deg: 0,
      hover_time_s: 0,
      camera_trigger: true,
      inspection_zone: "",
      acceptance_radius_m: 2,
    }]);
  };

  const updateWaypoint = (index: number, field: keyof Waypoint, value: number | boolean | string) => {
    const updated = waypoints.map((wp, i) => (i === index ? { ...wp, [field]: value } : wp));
    onChange(updated);
  };

  const removeWaypoint = (index: number) => {
    onChange(waypoints.filter((_, i) => i !== index));
  };

  const moveWaypoint = (index: number, direction: "up" | "down") => {
    const target = direction === "up" ? index - 1 : index + 1;
    if (target < 0 || target >= waypoints.length) return;
    const updated = [...waypoints];
    [updated[index], updated[target]] = [updated[target], updated[index]];
    onChange(updated);
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <MapPin className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">Waypoint Editor</CardTitle>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-full bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground">
            {waypoints.length} points
          </span>
          {!readOnly && (
            <button onClick={addWaypoint} className="flex items-center gap-1 rounded-md bg-primary/10 px-2 py-1 text-[10px] font-medium text-primary hover:bg-primary/20">
              <Plus className="h-3 w-3" /> Add
            </button>
          )}
        </div>
      </CardHeader>
      <CardContent className="p-0">
        <div className="max-h-[400px] overflow-y-auto scrollbar-thin px-4 pb-4">
          {waypoints.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
              <MapPin className="mb-2 h-6 w-6 opacity-30" />
              <p className="text-xs">No waypoints defined</p>
              {!readOnly && (
                <button onClick={addWaypoint} className="mt-2 rounded-md bg-primary/10 px-3 py-1 text-[11px] font-medium text-primary hover:bg-primary/20">
                  Add First Waypoint
                </button>
              )}
            </div>
          ) : (
            <div className="space-y-2">
              {waypoints.map((wp, i) => (
                <div key={i} className="rounded-lg border border-border/30 p-2.5 transition-all hover:border-primary/30">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <span className="flex h-5 w-5 items-center justify-center rounded-full bg-primary/10 text-[9px] font-bold text-primary">{i + 1}</span>
                      <span className="text-[10px] font-medium">WP-{String(i + 1).padStart(3, "0")}</span>
                      {wp.camera_trigger && <Camera className="h-3 w-3 text-primary" />}
                    </div>
                    {!readOnly && (
                      <div className="flex items-center gap-1">
                        <button onClick={() => moveWaypoint(i, "up")} disabled={i === 0} className="rounded p-0.5 text-muted-foreground hover:bg-muted disabled:opacity-30"><MoveUp className="h-3 w-3" /></button>
                        <button onClick={() => moveWaypoint(i, "down")} disabled={i === waypoints.length - 1} className="rounded p-0.5 text-muted-foreground hover:bg-muted disabled:opacity-30"><MoveDown className="h-3 w-3" /></button>
                        <button onClick={() => removeWaypoint(i)} className="rounded p-0.5 text-destructive hover:bg-destructive/10"><Trash2 className="h-3 w-3" /></button>
                      </div>
                    )}
                  </div>
                  <div className="grid grid-cols-2 gap-x-3 gap-y-1.5">
                    <FieldRow label="Lat" value={wp.latitude} onChange={(v) => updateWaypoint(i, "latitude", v)} readOnly={readOnly} />
                    <FieldRow label="Lng" value={wp.longitude} onChange={(v) => updateWaypoint(i, "longitude", v)} readOnly={readOnly} />
                    <FieldRow label="Alt (m)" value={wp.altitude_m} onChange={(v) => updateWaypoint(i, "altitude_m", v)} readOnly={readOnly} />
                    <FieldRow label="Speed (m/s)" value={wp.speed_m_s} onChange={(v) => updateWaypoint(i, "speed_m_s", v)} readOnly={readOnly} />
                    <FieldRow label="Heading" value={wp.heading_deg} onChange={(v) => updateWaypoint(i, "heading_deg", v)} readOnly={readOnly} type="number" />
                    <FieldRow label="Hover (s)" value={wp.hover_time_s} onChange={(v) => updateWaypoint(i, "hover_time_s", v)} readOnly={readOnly} />
                  </div>
                  {!readOnly && (
                    <label className="mt-1.5 flex items-center gap-1.5">
                      <input type="checkbox" checked={wp.camera_trigger} onChange={(e) => updateWaypoint(i, "camera_trigger", e.target.checked)} className="h-3 w-3 rounded border-border" />
                      <span className="text-[9px] text-muted-foreground">Capture image at this waypoint</span>
                    </label>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

function FieldRow({ label, value, onChange, readOnly, type = "number" }: { label: string; value: number | string; onChange: (v: number) => void; readOnly?: boolean; type?: string }) {
  return (
    <div className="flex items-center gap-1.5">
      <span className="w-12 text-[9px] text-muted-foreground">{label}</span>
      {readOnly ? (
        <span className="text-[10px] font-medium">{typeof value === "number" ? value.toFixed(4) : value}</span>
      ) : (
        <input
          type={type}
          value={typeof value === "number" ? value : value}
          onChange={(e) => onChange(parseFloat(e.target.value) || 0)}
          className="h-6 w-full rounded border border-border/30 bg-muted/20 px-1.5 text-[10px] text-foreground outline-none focus:border-primary/50"
          step={type === "number" ? "any" : undefined}
        />
      )}
    </div>
  );
}
