"use client";

import { Camera, CameraOff, MapPin, Clock } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import type { CameraCaptureResult } from "@/types/drone";

interface CameraPreviewProps {
  latestImage: CameraCaptureResult | null;
  onCapture: () => void;
  capturing: boolean;
  connected: boolean;
  images: CameraCaptureResult[];
}

export function CameraPreview({ latestImage, onCapture, capturing, connected, images }: CameraPreviewProps) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Camera className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">Camera</CardTitle>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={onCapture}
            disabled={!connected || capturing}
            className="flex items-center gap-1 rounded-md bg-primary/10 px-2 py-1 text-[10px] font-medium text-primary hover:bg-primary/20 disabled:opacity-50"
          >
            {capturing ? "..." : <Camera className="h-3 w-3" />}
            <span>Capture</span>
          </button>
          <span className="text-[10px] text-muted-foreground">{images.length} captured</span>
        </div>
      </CardHeader>
      <CardContent>
        {latestImage ? (
          <div className="space-y-2">
            <div className="flex aspect-video items-center justify-center rounded-lg border border-border/30 bg-gradient-to-br from-muted/50 to-muted/20">
              <Camera className="h-12 w-12 text-muted-foreground/30" />
            </div>
            <div className="grid grid-cols-2 gap-2 rounded-lg bg-muted/20 p-2">
              <MetaRow icon={<MapPin className="h-3 w-3" />} label="GPS" value={`${latestImage.latitude.toFixed(4)}, ${latestImage.longitude.toFixed(4)}`} />
              <MetaRow icon={<ArrowUpIcon />} label="Altitude" value={`${latestImage.altitude.toFixed(0)}m`} />
              <MetaRow icon={<CompassIcon />} label="Heading" value={`${latestImage.heading.toFixed(0)}°`} />
              <MetaRow icon={<Clock className="h-3 w-3" />} label="Size" value={`${(latestImage.file_size_bytes / 1024).toFixed(0)} KB`} />
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
            <CameraOff className="mb-2 h-8 w-8 opacity-30" />
            <p className="text-xs">No images captured</p>
            <p className="text-[10px] text-muted-foreground/60">Connect drone and capture images</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function MetaRow({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div className="flex items-center gap-1.5">
      <span className="text-muted-foreground">{icon}</span>
      <span className="text-[9px] text-muted-foreground">{label}</span>
      <span className="ml-auto text-[9px] font-medium">{value}</span>
    </div>
  );
}

function ArrowUpIcon() { return <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 19V5m-7 7 7-7 7 7" /></svg>; }
function CompassIcon() { return <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88" /></svg>; }
