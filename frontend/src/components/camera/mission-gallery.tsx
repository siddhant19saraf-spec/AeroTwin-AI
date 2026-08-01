"use client";

import { FolderOpen, Image as ImageIcon, ChevronRight, Clock, HardDrive } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { formatBytes } from "@/lib/utils";
import type { MediaMissionFolder } from "@/types/camera";

interface MissionGalleryProps {
  folders: MediaMissionFolder[];
  onSelectMission: (missionId: string) => void;
}

export function MissionGallery({ folders, onSelectMission }: MissionGalleryProps) {
  if (folders.length === 0) {
    return (
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <FolderOpen className="h-4 w-4 text-primary" />
            <CardTitle className="text-base">Mission Gallery</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
            <FolderOpen className="mb-2 h-8 w-8 opacity-30" />
            <p className="text-xs">No mission folders</p>
            <p className="text-[10px] text-muted-foreground/60">Captures with mission IDs appear here</p>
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
            <FolderOpen className="h-4 w-4 text-primary" />
            <CardTitle className="text-base">Mission Gallery</CardTitle>
          </div>
          <span className="text-[10px] text-muted-foreground">{folders.length} missions</span>
        </div>
      </CardHeader>
      <CardContent className="space-y-2">
        {folders.map((folder) => (
          <button
            key={folder.mission_id}
            onClick={() => onSelectMission(folder.mission_id)}
            className="w-full rounded-lg border border-border/30 bg-muted/10 p-3 text-left transition-colors hover:bg-muted/20"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ImageIcon className="h-4 w-4 text-primary" />
                <div>
                  <p className="text-sm font-medium">{folder.mission_name}</p>
                  <p className="text-[10px] text-muted-foreground">{folder.mission_id.slice(0, 12)}...</p>
                </div>
              </div>
              <ChevronRight className="h-4 w-4 text-muted-foreground" />
            </div>
            <div className="mt-2 flex items-center gap-4 text-[10px] text-muted-foreground">
              <span className="flex items-center gap-1">
                <ImageIcon className="h-3 w-3" /> {folder.media_count} files
              </span>
              <span className="flex items-center gap-1">
                <HardDrive className="h-3 w-3" /> {formatBytes(folder.total_size_bytes)}
              </span>
              {folder.last_captured_at && (
                <span className="flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  {new Date(folder.last_captured_at).toLocaleDateString()}
                </span>
              )}
            </div>
            {folder.thumbnail_paths.length > 0 && (
              <div className="mt-2 flex gap-1">
                {folder.thumbnail_paths.map((_, i) => (
                  <div key={i} className="h-6 w-6 rounded bg-muted" />
                ))}
              </div>
            )}
          </button>
        ))}
      </CardContent>
    </Card>
  );
}
