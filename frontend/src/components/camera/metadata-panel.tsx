"use client";

import { Info, MapPin, Navigation, Thermometer, Wind, Droplets, Camera } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { Badge } from "@/components/ui/badge";
import type { MediaInfo } from "@/types/camera";

interface MetadataPanelProps {
  media: MediaInfo | null;
}

export function MetadataPanel({ media }: MetadataPanelProps) {
  if (!media) {
    return (
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Info className="h-4 w-4 text-primary" />
            <CardTitle className="text-base">Metadata</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
            <Info className="mb-2 h-8 w-8 opacity-30" />
            <p className="text-xs">No media selected</p>
            <p className="text-[10px] text-muted-foreground/60">Click a photo to view metadata</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  const meta = media.metadata;
  const weatherItems = [
    { icon: <Thermometer className="h-3 w-3" />, label: "Temperature", value: meta.weather_temperature_c != null ? `${meta.weather_temperature_c.toFixed(0)}°C` : "---" },
    { icon: <Droplets className="h-3 w-3" />, label: "Humidity", value: meta.weather_humidity_percent != null ? `${meta.weather_humidity_percent.toFixed(0)}%` : "---" },
    { icon: <Wind className="h-3 w-3" />, label: "Wind", value: meta.weather_wind_speed_ms != null ? `${meta.weather_wind_speed_ms.toFixed(1)} m/s` : "---" },
  ];

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Info className="h-4 w-4 text-primary" />
            <CardTitle className="text-base">Metadata</CardTitle>
          </div>
          <Badge variant="outline" className="text-[9px]">{meta.capture_mode}</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="rounded-lg bg-muted/20 p-2.5">
          <p className="mb-1.5 flex items-center gap-1 text-[9px] font-medium text-muted-foreground">
            <MapPin className="h-3 w-3" /> GPS POSITION
          </p>
          <div className="space-y-1 text-[11px]">
            <p><span className="text-muted-foreground">Lat:</span> {meta.latitude.toFixed(6)}</p>
            <p><span className="text-muted-foreground">Lng:</span> {meta.longitude.toFixed(6)}</p>
            <p><span className="text-muted-foreground">Alt:</span> {meta.altitude.toFixed(1)}m (rel: {meta.relative_altitude.toFixed(1)}m)</p>
            <p><span className="text-muted-foreground">GPS Fix:</span> {meta.gps_fix} ({meta.satellite_count} sats)</p>
          </div>
        </div>

        <div className="rounded-lg bg-muted/20 p-2.5">
          <p className="mb-1.5 flex items-center gap-1 text-[9px] font-medium text-muted-foreground">
            <Navigation className="h-3 w-3" /> ATTITUDE
          </p>
          <div className="grid grid-cols-3 gap-2 text-center text-[11px]">
            <div><span className="text-muted-foreground">Roll</span><p className="font-mono">{meta.roll.toFixed(1)}°</p></div>
            <div><span className="text-muted-foreground">Pitch</span><p className="font-mono">{meta.pitch.toFixed(1)}°</p></div>
            <div><span className="text-muted-foreground">Yaw</span><p className="font-mono">{meta.yaw.toFixed(1)}°</p></div>
          </div>
          <div className="mt-1 flex justify-between text-[11px]">
            <span><span className="text-muted-foreground">Heading:</span> {meta.heading.toFixed(0)}°</span>
            <span><span className="text-muted-foreground">Speed:</span> {meta.ground_speed.toFixed(1)} m/s</span>
          </div>
        </div>

        <div className="rounded-lg bg-muted/20 p-2.5">
          <p className="mb-1.5 flex items-center gap-1 text-[9px] font-medium text-muted-foreground">
            <Camera className="h-3 w-3" /> CAPTURE INFO
          </p>
          <div className="space-y-1 text-[11px]">
            <p><span className="text-muted-foreground">Drone:</span> {meta.drone_id}</p>
            <p><span className="text-muted-foreground">Camera:</span> {meta.camera_id}</p>
            <p><span className="text-muted-foreground">Flight Mode:</span> {meta.flight_mode}</p>
            <p><span className="text-muted-foreground">Battery:</span> {meta.battery_percent.toFixed(0)}%</p>
            <p><span className="text-muted-foreground">Timestamp:</span> {new Date(meta.timestamp).toLocaleString()}</p>
          </div>
        </div>

        {meta.weather_temperature_c != null && (
          <div className="rounded-lg bg-muted/20 p-2.5">
            <p className="mb-1.5 text-[9px] font-medium text-muted-foreground">WEATHER</p>
            <div className="grid grid-cols-3 gap-2">
              {weatherItems.map((item, i) => (
                <div key={i} className="flex flex-col items-center gap-0.5">
                  <span className="text-muted-foreground">{item.icon}</span>
                  <span className="text-[9px] text-muted-foreground">{item.label}</span>
                  <span className="text-[10px] font-medium">{item.value}</span>
                </div>
              ))}
            </div>
            {meta.weather_condition && (
              <p className="mt-1 text-center text-[10px] text-muted-foreground">{meta.weather_condition}</p>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
