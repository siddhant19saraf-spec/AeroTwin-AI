"use client";

import { Camera, CameraOff, Video, VideoOff, Zap, RotateCcw, AlertCircle } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { CameraInfo, CameraHealth, CaptureResult } from "@/types/camera";

interface LiveCameraPanelProps {
  camera: CameraInfo | null;
  health: CameraHealth | null;
  capturing: boolean;
  recording: boolean;
  autoCapturing: boolean;
  lastCapture: CaptureResult | null;
  onCapture: () => void;
  onBurst: () => void;
  onStartRecording: () => void;
  onStopRecording: () => void;
  onStartAuto: () => void;
  onStopAuto: () => void;
  onEmergency: () => void;
}

export function LiveCameraPanel({
  camera,
  health,
  capturing,
  recording,
  autoCapturing,
  lastCapture,
  onCapture,
  onBurst,
  onStartRecording,
  onStopRecording,
  onStartAuto,
  onStopAuto,
  onEmergency,
}: LiveCameraPanelProps) {
  const connected = camera?.connected ?? false;
  const status = camera?.status ?? "disconnected";

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {connected ? <Camera className="h-5 w-5 text-primary" /> : <CameraOff className="h-5 w-5 text-muted-foreground" />}
            <CardTitle className="text-base">Live Camera</CardTitle>
          </div>
          <div className="flex items-center gap-2">
            {recording && <Badge variant="destructive" className="animate-pulse">REC</Badge>}
            {autoCapturing && <Badge variant="secondary">AUTO</Badge>}
            <Badge variant={connected ? "default" : "secondary"}>{status}</Badge>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex aspect-video items-center justify-center rounded-lg border border-border/30 bg-gradient-to-br from-muted/50 to-muted/20">
          {connected ? (
            <div className="flex flex-col items-center gap-2 text-muted-foreground">
              <Camera className="h-16 w-16 opacity-20" />
              <span className="text-xs">Live Preview</span>
              <span className="text-[10px] opacity-60">{camera?.resolution_width}x{camera?.resolution_height} @ {camera?.frame_rate}fps</span>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2 text-muted-foreground">
              <CameraOff className="h-16 w-16 opacity-20" />
              <span className="text-xs">Camera disconnected</span>
            </div>
          )}
        </div>

        {health && (
          <div className="grid grid-cols-3 gap-2 rounded-lg bg-muted/20 p-2">
            <div className="text-center">
              <p className="text-[9px] text-muted-foreground">Battery</p>
              <p className="text-xs font-medium">{health.battery_level != null ? `${health.battery_level.toFixed(0)}%` : "---"}</p>
            </div>
            <div className="text-center">
              <p className="text-[9px] text-muted-foreground">Temp</p>
              <p className="text-xs font-medium">{health.temperature_c != null ? `${health.temperature_c.toFixed(0)}°C` : "---"}</p>
            </div>
            <div className="text-center">
              <p className="text-[9px] text-muted-foreground">Storage</p>
              <p className="text-xs font-medium">{health.storage_remaining_mb != null ? `${(health.storage_remaining_mb / 1024).toFixed(0)}GB` : "---"}</p>
            </div>
          </div>
        )}

        {health && health.warnings.length > 0 && (
          <div className="flex items-start gap-2 rounded-lg bg-warning/10 p-2">
            <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warning" />
            <div className="text-[10px] text-warning">{health.warnings[0]}</div>
          </div>
        )}

        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={onCapture} disabled={!connected || capturing}>
            {capturing ? <RotateCcw className="mr-1 h-3.5 w-3.5 animate-spin" /> : <Camera className="mr-1 h-3.5 w-3.5" />}
            Capture
          </Button>
          <Button size="sm" variant="secondary" onClick={onBurst} disabled={!connected || capturing}>
            <Zap className="mr-1 h-3.5 w-3.5" /> Burst
          </Button>
          {recording ? (
            <Button size="sm" variant="destructive" onClick={onStopRecording}>
              <VideoOff className="mr-1 h-3.5 w-3.5" /> Stop
            </Button>
          ) : (
            <Button size="sm" variant="secondary" onClick={onStartRecording} disabled={!connected}>
              <Video className="mr-1 h-3.5 w-3.5" /> Record
            </Button>
          )}
          {autoCapturing ? (
            <Button size="sm" variant="destructive" onClick={onStopAuto}>
              Stop Auto
            </Button>
          ) : (
            <Button size="sm" variant="outline" onClick={onStartAuto} disabled={!connected}>
              Auto Capture
            </Button>
          )}
          <Button size="sm" variant="ghost" className="text-destructive" onClick={onEmergency} disabled={!connected}>
            <AlertCircle className="mr-1 h-3.5 w-3.5" /> Emergency
          </Button>
        </div>

        {lastCapture?.success && lastCapture.media && (
          <div className="rounded-lg bg-success/5 p-2">
            <p className="text-[10px] text-success">Captured: {lastCapture.media.filename}</p>
            <p className="text-[9px] text-muted-foreground">
              {lastCapture.media.metadata.latitude.toFixed(4)}, {lastCapture.media.metadata.longitude.toFixed(4)}
              {" | "}
              {lastCapture.media.metadata.altitude.toFixed(0)}m
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
