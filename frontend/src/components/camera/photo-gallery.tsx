"use client";

import { Image as ImageIcon, Download, Trash2, MapPin, Clock, Camera } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { formatBytes } from "@/lib/utils";
import type { MediaInfo } from "@/types/camera";

interface PhotoGalleryProps {
  mediaList: MediaInfo[];
  onSelect: (media: MediaInfo) => void;
  onDelete: (mediaId: string) => void;
  onDownload: (mediaId: string) => void;
}

export function PhotoGallery({ mediaList, onSelect, onDelete, onDownload }: PhotoGalleryProps) {
  const images = mediaList.filter((m) => m.media_type === "image");
  if (images.length === 0) {
    return (
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <ImageIcon className="h-4 w-4 text-primary" />
            <CardTitle className="text-base">Photo Gallery</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
            <Camera className="mb-2 h-8 w-8 opacity-30" />
            <p className="text-xs">No photos captured</p>
            <p className="text-[10px] text-muted-foreground/60">Capture images to see them here</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ImageIcon className="h-4 w-4 text-primary" />
            <CardTitle className="text-base">Photo Gallery</CardTitle>
          </div>
          <span className="text-[10px] text-muted-foreground">{images.length} photos</span>
        </div>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
          {images.map((media) => (
            <div
              key={media.id}
              className="group relative cursor-pointer overflow-hidden rounded-lg border border-border/30 bg-muted/20"
              onClick={() => onSelect(media)}
            >
              <div className="flex aspect-square items-center justify-center bg-gradient-to-br from-muted/50 to-muted/20">
                <ImageIcon className="h-8 w-8 text-muted-foreground/30" />
              </div>
              <div className="absolute inset-0 flex items-end bg-gradient-to-t from-black/60 to-transparent p-2 opacity-0 transition-opacity group-hover:opacity-100">
                <div className="flex w-full items-center justify-between">
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-1 text-[9px] text-white/80">
                      <MapPin className="h-2.5 w-2.5" />
                      {media.metadata.latitude.toFixed(3)}, {media.metadata.longitude.toFixed(3)}
                    </div>
                    <div className="flex items-center gap-1 text-[8px] text-white/60">
                      <Clock className="h-2 w-2" />
                      {new Date(media.created_at).toLocaleTimeString()}
                    </div>
                  </div>
                </div>
              </div>
              <div className="absolute right-1 top-1 flex gap-0.5 opacity-0 transition-opacity group-hover:opacity-100">
                <button
                  onClick={(e) => { e.stopPropagation(); onDownload(media.id); }}
                  className="rounded bg-black/50 p-1 text-white hover:bg-black/70"
                >
                  <Download className="h-3 w-3" />
                </button>
                <button
                  onClick={(e) => { e.stopPropagation(); onDelete(media.id); }}
                  className="rounded bg-black/50 p-1 text-white hover:bg-black/70"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
              <div className="absolute bottom-1 left-1">
                <span className="rounded bg-black/50 px-1 py-0.5 text-[8px] text-white">{formatBytes(media.file_size_bytes)}</span>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
