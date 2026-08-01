"use client";

import { Image as ImageIcon, Eye, EyeOff, Layers } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export interface Detection {
  detection_id: string;
  defect_type: string;
  severity: string;
  confidence_score: number;
  bbox: { x_min: number; y_min: number; x_max: number; y_max: number; width: number; height: number };
}

interface ImageViewerProps {
  imageUrl: string;
  annotatedUrl: string | null;
  showAnnotated: boolean;
  onToggleAnnotated: () => void;
  detections: Detection[];
  loading: boolean;
}

const SEVERITY_COLORS: Record<string, string> = {
  critical: "bg-red-500",
  high: "bg-orange-500",
  medium: "bg-yellow-500",
  low: "bg-green-500",
  normal: "bg-gray-400",
};

export function ImageViewer({ imageUrl, annotatedUrl, showAnnotated, onToggleAnnotated, detections, loading }: ImageViewerProps) {
  const displayUrl = showAnnotated && annotatedUrl ? annotatedUrl : imageUrl;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ImageIcon className="h-4 w-4 text-primary" />
            <CardTitle className="text-sm">Image Viewer</CardTitle>
          </div>
          <div className="flex items-center gap-2">
            {annotatedUrl && (
              <Button size="sm" variant="outline" onClick={onToggleAnnotated}>
                {showAnnotated ? <EyeOff className="mr-1 h-3.5 w-3.5" /> : <Eye className="mr-1 h-3.5 w-3.5" />}
                {showAnnotated ? "Original" : "Annotated"}
              </Button>
            )}
            <Badge variant="outline" className="text-[9px]">{detections.length} detections</Badge>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="flex aspect-video items-center justify-center rounded-lg border border-border/30 bg-muted/20">
            <div className="flex flex-col items-center gap-2 text-muted-foreground">
              <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
              <span className="text-xs">Processing...</span>
            </div>
          </div>
        ) : displayUrl ? (
          <div className="relative overflow-hidden rounded-lg border border-border/30 bg-muted/10">
            <div className="flex aspect-video items-center justify-center bg-gradient-to-br from-muted/50 to-muted/20">
              <ImageIcon className="h-20 w-20 text-muted-foreground/20" />
            </div>
            {detections.length > 0 && (
              <div className="absolute bottom-2 left-2 flex flex-wrap gap-1">
                {Array.from(new Set(detections.map((d) => d.severity))).map((sev) => (
                  <Badge key={sev} className={`${SEVERITY_COLORS[sev] || "bg-gray-500"} text-[8px] text-white`}>
                    {sev} ({detections.filter((d) => d.severity === sev).length})
                  </Badge>
                ))}
              </div>
            )}
          </div>
        ) : (
          <div className="flex aspect-video items-center justify-center rounded-lg border border-border/30 bg-muted/20">
            <div className="flex flex-col items-center gap-2 text-muted-foreground">
              <ImageIcon className="h-12 w-12 opacity-30" />
              <span className="text-xs">No image selected</span>
            </div>
          </div>
        )}

        {detections.length > 0 && (
          <div className="mt-3 space-y-1">
            <p className="flex items-center gap-1 text-[10px] font-medium text-muted-foreground">
              <Layers className="h-3 w-3" /> Detections
            </p>
            <div className="max-h-32 space-y-1 overflow-y-auto">
              {detections.map((det) => (
                <div key={det.detection_id} className="flex items-center justify-between rounded bg-muted/10 px-2 py-1">
                  <div className="flex items-center gap-2">
                    <span className={`h-1.5 w-1.5 rounded-full ${SEVERITY_COLORS[det.severity] || "bg-gray-400"}`} />
                    <span className="text-[10px]">{det.defect_type.replace(/_/g, " ")}</span>
                  </div>
                  <span className="text-[9px] text-muted-foreground">{(det.confidence_score * 100).toFixed(0)}%</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
