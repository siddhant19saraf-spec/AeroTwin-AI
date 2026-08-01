"use client";

import { AlertTriangle, Search, RefreshCw, Camera, Gauge, Activity } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export interface InspectionResult {
  id: string;
  filename: string;
  status: string;
  total_defects: number;
  overall_risk_score: number;
  average_confidence: number;
  inspected_at: string;
  detector_used: string;
}

interface InspectionDashboardProps {
  inspections: InspectionResult[];
  stats: {
    total: number;
    critical: number;
    high: number;
    medium: number;
    low: number;
    avgConfidence: number;
    avgRiskScore: number;
  };
  onSelectInspection: (id: string) => void;
  onRefresh: () => void;
}

export function InspectionDashboard({ inspections, stats, onSelectInspection, onRefresh }: InspectionDashboardProps) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Camera className="h-5 w-5 text-primary" />
          <h2 className="text-lg font-semibold">Inspection Dashboard</h2>
        </div>
        <Button size="sm" variant="outline" onClick={onRefresh}>
          <RefreshCw className="mr-1 h-4 w-4" /> Refresh
        </Button>
      </div>

      <div className="grid grid-cols-4 gap-3">
        <Card>
          <CardContent className="p-3">
            <div className="flex items-center justify-between">
              <p className="text-[10px] text-muted-foreground">Total</p>
              <Activity className="h-3.5 w-3.5 text-muted-foreground" />
            </div>
            <p className="mt-1 text-xl font-bold">{stats.total}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-3">
            <div className="flex items-center justify-between">
              <p className="text-[10px] text-muted-foreground">Critical</p>
              <AlertTriangle className="h-3.5 w-3.5 text-destructive" />
            </div>
            <p className="mt-1 text-xl font-bold text-destructive">{stats.critical}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-3">
            <div className="flex items-center justify-between">
              <p className="text-[10px] text-muted-foreground">High</p>
              <AlertTriangle className="h-3.5 w-3.5 text-orange-500" />
            </div>
            <p className="mt-1 text-xl font-bold text-orange-500">{stats.high}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-3">
            <div className="flex items-center justify-between">
              <p className="text-[10px] text-muted-foreground">Avg Confidence</p>
              <Gauge className="h-3.5 w-3.5 text-primary" />
            </div>
            <p className="mt-1 text-xl font-bold">{(stats.avgConfidence * 100).toFixed(0)}%</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Search className="h-4 w-4 text-primary" />
            <CardTitle className="text-sm">Recent Inspections</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          {inspections.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
              <Camera className="mb-2 h-8 w-8 opacity-30" />
              <p className="text-xs">No inspections yet</p>
              <p className="text-[10px] text-muted-foreground/60">Upload images to start inspection</p>
            </div>
          ) : (
            <div className="space-y-2">
              {inspections.map((insp) => (
                <button
                  key={insp.id}
                  onClick={() => onSelectInspection(insp.id)}
                  className="w-full rounded-lg border border-border/30 bg-muted/10 p-3 text-left transition-colors hover:bg-muted/20"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium">{insp.filename}</span>
                      <Badge variant={insp.status === "completed" ? "default" : "secondary"} className="text-[9px]">
                        {insp.status}
                      </Badge>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] text-muted-foreground">{insp.detector_used}</span>
                      <span className={`text-xs font-bold ${
                        insp.overall_risk_score > 0.7 ? "text-destructive" :
                        insp.overall_risk_score > 0.4 ? "text-warning" : "text-success"
                      }`}>
                        {(insp.overall_risk_score * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                  <div className="mt-1 flex items-center gap-3 text-[10px] text-muted-foreground">
                    <span>{insp.total_defects} defects</span>
                    <span>{(insp.average_confidence * 100).toFixed(0)}% conf</span>
                    <span>{new Date(insp.inspected_at).toLocaleString()}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
