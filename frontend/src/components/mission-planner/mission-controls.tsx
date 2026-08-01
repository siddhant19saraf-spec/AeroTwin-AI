"use client";

import { Play, Pause, RotateCcw, Square, ArrowLeftFromLine, AlertTriangle, Upload, SendHorizontal } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { cn } from "@/lib/utils";

interface MissionControlsProps {
  missionState: string;
  onArm: () => void;
  onDisarm: () => void;
  onTakeoff: () => void;
  onLand: () => void;
  onRTL: () => void;
  onPause: () => void;
  onResume: () => void;
  onCancel: () => void;
  onEmergencyStop: () => void;
  onUpload: () => void;
  onExecute: () => void;
  loading: string | null;
  connected: boolean;
}

export function MissionControls({
  missionState, onArm, onTakeoff, onLand, onRTL,
  onPause, onResume, onCancel, onEmergencyStop, onUpload, onExecute,
  loading, connected,
}: MissionControlsProps) {
  const isActive = missionState === "active";
  const isPaused = missionState === "paused";

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <SendHorizontal className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">Mission Controls</CardTitle>
        </div>
        <span className={cn("rounded-full px-2 py-0.5 text-[10px] font-medium capitalize",
          isActive ? "bg-success/10 text-success" : isPaused ? "bg-warning/10 text-warning" : "bg-muted text-muted-foreground"
        )}>
          {missionState || "idle"}
        </span>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="grid grid-cols-3 gap-2">
          <ControlButton label="Upload" icon={<Upload className="h-3.5 w-3.5" />} onClick={onUpload} disabled={!connected || isActive} loading={loading === "upload"} variant="default" />
          <ControlButton label="Execute" icon={<Play className="h-3.5 w-3.5" />} onClick={onExecute} disabled={!connected || isActive} loading={loading === "execute"} variant="success" />
          <ControlButton label="Arm" icon={<SendHorizontal className="h-3.5 w-3.5" />} onClick={onArm} disabled={!connected || isActive} loading={loading === "arm"} variant="default" />
        </div>

        <div className="grid grid-cols-4 gap-2">
          <ControlButton label="Pause" icon={<Pause className="h-3.5 w-3.5" />} onClick={onPause} disabled={!isActive} loading={loading === "pause"} variant="warning" />
          <ControlButton label="Resume" icon={<RotateCcw className="h-3.5 w-3.5" />} onClick={onResume} disabled={!isPaused} loading={loading === "resume"} variant="success" />
          <ControlButton label="RTL" icon={<ArrowLeftFromLine className="h-3.5 w-3.5" />} onClick={onRTL} disabled={!connected || (!isActive && !isPaused)} loading={loading === "rtl"} variant="warning" />
          <ControlButton label="Cancel" icon={<Square className="h-3.5 w-3.5" />} onClick={onCancel} disabled={!isActive && !isPaused} loading={loading === "cancel"} variant="danger" />
        </div>

        <div className="grid grid-cols-3 gap-2">
          <ControlButton label="Takeoff" icon={<ArrowLeftFromLine className="h-3.5 w-3.5 rotate-90" />} onClick={onTakeoff} disabled={!connected} loading={loading === "takeoff"} variant="default" />
          <ControlButton label="Land" icon={<ArrowLeftFromLine className="h-3.5 w-3.5 -rotate-90" />} onClick={onLand} disabled={!connected} loading={loading === "land"} variant="default" />
          <ControlButton label="EMERGENCY" icon={<AlertTriangle className="h-3.5 w-3.5" />} onClick={onEmergencyStop} loading={loading === "emergency_stop"} variant="danger" />
        </div>
      </CardContent>
    </Card>
  );
}

function ControlButton({ label, icon, onClick, disabled, loading, variant = "default" }: {
  label: string; icon: React.ReactNode; onClick: () => void; disabled?: boolean; loading?: boolean; variant?: "default" | "success" | "warning" | "danger";
}) {
  const variantStyles = {
    default: "bg-muted/50 text-foreground hover:bg-muted border-border/30",
    success: "bg-success/10 text-success hover:bg-success/20 border-success/20",
    warning: "bg-warning/10 text-warning hover:bg-warning/20 border-warning/20",
    danger: "bg-destructive/10 text-destructive hover:bg-destructive/20 border-destructive/20",
  };

  return (
    <button
      onClick={onClick}
      disabled={disabled || !!loading}
      className={cn(
        "flex flex-col items-center gap-1 rounded-lg border p-2 text-[10px] font-medium transition-all hover:shadow-sm",
        variantStyles[variant],
        disabled && "opacity-40 cursor-not-allowed",
      )}
    >
      {icon}
      <span>{loading || label}</span>
    </button>
  );
}
