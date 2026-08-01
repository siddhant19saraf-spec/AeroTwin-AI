"use client";

import { ClipboardCheck, CheckCircle2, XCircle, AlertTriangle, Loader2 } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { cn } from "@/lib/utils";
import type { PreFlightCheckResult } from "@/types/drone";

interface PreFlightChecklistProps {
  result: PreFlightCheckResult | null;
  onRunCheck: () => void;
  running: boolean;
}

export function PreFlightChecklist({ result, onRunCheck, running }: PreFlightChecklistProps) {
  const checks = result ? [
    { label: "GPS Lock (3D Fix)", passed: result.gps_lock },
    { label: "Battery OK", passed: result.battery_ok },
    { label: "Compass Calibrated", passed: result.compass_ok },
    { label: "Weather Conditions Safe", passed: result.weather_ok },
    { label: "Geofence Valid", passed: result.geofence_valid },
    { label: "RTL Configured", passed: result.rtl_valid },
    { label: "Mission Valid", passed: result.mission_valid },
  ] : [];

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <ClipboardCheck className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">Pre-Flight Checklist</CardTitle>
        </div>
        <button
          onClick={onRunCheck}
          disabled={running}
          className="flex items-center gap-1 rounded-md bg-primary/10 px-2 py-1 text-[10px] font-medium text-primary hover:bg-primary/20 disabled:opacity-50"
        >
          {running ? <Loader2 className="h-3 w-3 animate-spin" /> : <ClipboardCheck className="h-3 w-3" />}
          <span>{running ? "Running..." : result ? "Re-check" : "Run Checks"}</span>
        </button>
      </CardHeader>
      <CardContent className="space-y-2">
        {result ? (
          <>
            <div className={cn(
              "flex items-center gap-2 rounded-lg border p-2.5",
              result.passed ? "border-success/30 bg-success/5" : "border-destructive/30 bg-destructive/5"
            )}>
              {result.passed ? (
                <CheckCircle2 className="h-5 w-5 text-success" />
              ) : (
                <XCircle className="h-5 w-5 text-destructive" />
              )}
              <span className={cn("text-xs font-medium", result.passed ? "text-success" : "text-destructive")}>
                {result.passed ? "All Checks Passed" : `${result.errors.length} Issues Found`}
              </span>
            </div>

            <div className="space-y-1">
              {checks.map((check) => (
                <div key={check.label} className="flex items-center justify-between rounded-md bg-muted/20 px-2 py-1.5">
                  <div className="flex items-center gap-1.5">
                    {check.passed ? (
                      <CheckCircle2 className="h-3 w-3 text-success" />
                    ) : (
                      <XCircle className="h-3 w-3 text-destructive" />
                    )}
                    <span className="text-[10px] text-muted-foreground">{check.label}</span>
                  </div>
                  <span className={cn("text-[9px] font-medium", check.passed ? "text-success" : "text-destructive")}>
                    {check.passed ? "PASS" : "FAIL"}
                  </span>
                </div>
              ))}
            </div>

            {result.errors.length > 0 && (
              <div className="rounded-lg border border-destructive/20 bg-destructive/5 p-2">
                <p className="mb-1 flex items-center gap-1 text-[9px] font-medium text-destructive">
                  <AlertTriangle className="h-3 w-3" /> Errors
                </p>
                {result.errors.map((err, i) => (
                  <p key={i} className="text-[9px] text-destructive/80 pl-4">• {err}</p>
                ))}
              </div>
            )}
          </>
        ) : (
          <div className="flex flex-col items-center justify-center py-6 text-muted-foreground">
            <ClipboardCheck className="mb-2 h-6 w-6 opacity-30" />
            <p className="text-xs">Run pre-flight checklist</p>
            <p className="text-[10px] text-muted-foreground/60">before arming the drone</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
