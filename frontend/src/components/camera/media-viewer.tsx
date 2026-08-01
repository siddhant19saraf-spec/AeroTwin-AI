"use client";

import { X, Download, Trash2, Image as ImageIcon } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { Badge } from "@/components/ui/badge";
import { formatBytes } from "@/lib/utils";
import type { MediaInfo } from "@/types/camera";

interface MediaViewerProps {
  media: MediaInfo | null;
  onClose: () => void;
  onDownload: (mediaId: string) => void;
  onDelete: (mediaId: string) => void;
}

export function MediaViewer({ media, onClose, onDownload, onDelete }: MediaViewerProps) {
  if (!media) return null;

  const meta = media.metadata;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ImageIcon className="h-4 w-4 text-primary" />
            <CardTitle className="text-base">Media Viewer</CardTitle>
          </div>
          <div className="flex items-center gap-1">
            <Badge variant="outline" className="text-[9px]">{media.media_type}</Badge>
            <Badge variant="outline" className="text-[9px]">{meta.capture_mode}</Badge>
            <button onClick={onClose} className="rounded p-1 hover:bg-muted">
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex aspect-video items-center justify-center rounded-lg border border-border/30 bg-gradient-to-br from-muted/50 to-muted/20">
          <ImageIcon className="h-20 w-20 text-muted-foreground/20" />
        </div>

        <div className="flex gap-2">
          <button
            onClick={() => onDownload(media.id)}
            className="flex items-center gap-1 rounded-md bg-primary/10 px-3 py-1.5 text-xs font-medium text-primary hover:bg-primary/20"
          >
            <Download className="h-3.5 w-3.5" /> Download
          </button>
          <button
            onClick={() => onDelete(media.id)}
            className="flex items-center gap-1 rounded-md bg-destructive/10 px-3 py-1.5 text-xs font-medium text-destructive hover:bg-destructive/20"
          >
            <Trash2 className="h-3.5 w-3.5" /> Delete
          </button>
        </div>

        <div className="rounded-lg bg-muted/20 p-3">
          <p className="mb-2 text-[10px] font-medium text-muted-foreground">FILE INFO</p>
          <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-[11px]">
            <MetaRow label="Filename" value={media.filename} />
            <MetaRow label="Size" value={formatBytes(media.file_size_bytes)} />
            <MetaRow label="Format" value={media.format.toUpperCase()} />
            <MetaRow label="Resolution" value={media.width > 0 ? `${media.width}x${media.height}` : "---"} />
            <MetaRow label="Checksum" value={media.checksum ? media.checksum.slice(0, 12) + "..." : "---"} />
            <MetaRow label="Created" value={new Date(media.created_at).toLocaleString()} />
          </div>
        </div>

        <div className="rounded-lg bg-muted/20 p-3">
          <p className="mb-2 text-[10px] font-medium text-muted-foreground">GPS & FLIGHT</p>
          <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-[11px]">
            <MetaRow label="Latitude" value={meta.latitude.toFixed(6)} />
            <MetaRow label="Longitude" value={meta.longitude.toFixed(6)} />
            <MetaRow label="Altitude" value={`${meta.altitude.toFixed(1)}m`} />
            <MetaRow label="Rel. Altitude" value={`${meta.relative_altitude.toFixed(1)}m`} />
            <MetaRow label="Heading" value={`${meta.heading.toFixed(1)}°`} />
            <MetaRow label="Ground Speed" value={`${meta.ground_speed.toFixed(1)} m/s`} />
            <MetaRow label="GPS Fix" value={`${meta.gps_fix}`} />
            <MetaRow label="Satellites" value={`${meta.satellite_count}`} />
            <MetaRow label="Flight Mode" value={meta.flight_mode} />
            <MetaRow label="Battery" value={`${meta.battery_percent.toFixed(0)}%`} />
          </div>
        </div>

        <div className="rounded-lg bg-muted/20 p-3">
          <p className="mb-2 text-[10px] font-medium text-muted-foreground">ORIENTATION</p>
          <div className="grid grid-cols-3 gap-2 text-center">
            <div>
              <p className="text-[9px] text-muted-foreground">Roll</p>
              <p className="text-xs font-mono">{meta.roll.toFixed(1)}°</p>
            </div>
            <div>
              <p className="text-[9px] text-muted-foreground">Pitch</p>
              <p className="text-xs font-mono">{meta.pitch.toFixed(1)}°</p>
            </div>
            <div>
              <p className="text-[9px] text-muted-foreground">Yaw</p>
              <p className="text-xs font-mono">{meta.yaw.toFixed(1)}°</p>
            </div>
          </div>
        </div>

        {media.tags.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {media.tags.map((tag, i) => (
              <Badge key={i} variant="outline" className="text-[9px]">{tag}</Badge>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function MetaRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-mono">{value}</span>
    </div>
  );
}
