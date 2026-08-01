"use client";

import { Map, Drone, Crosshair, Route, Navigation } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { cn } from "@/lib/utils";
import { useDashboardStore } from "@/stores/dashboard-store";

const riskColors: Record<string, string> = {
  low: "bg-success border-success/30 shadow-success/20",
  medium: "bg-warning border-warning/30 shadow-warning/20",
  high: "bg-orange-500 border-orange-500/30 shadow-orange-500/20",
  critical: "bg-destructive border-destructive/30 shadow-destructive/20",
};

const towerStatusColors: Record<string, string> = {
  active: "bg-success",
  inspection: "bg-primary animate-pulse",
  maintenance: "bg-chart-3",
  offline: "bg-muted-foreground",
};

const missionRoutes = [
  { from: "T-241", to: "R-118", active: true },
  { from: "R-118", to: "G-089", active: false },
  { from: "G-089", to: "M-034", active: true },
  { from: "M-034", to: "P-312", active: false },
  { from: "P-312", to: "A-127", active: false },
  { from: "A-127", to: "C-045", active: true },
  { from: "C-045", to: "K-211", active: false },
  { from: "K-211", to: "S-056", active: false },
  { from: "S-056", to: "T-241", active: false },
];

const dronePositions = [
  { id: "R4-127", tower: "T-241", progress: 85 },
  { id: "R4-128", tower: "M-034", progress: 32 },
];

export function TelecomMap() {
  const towers = useDashboardStore((s) => s.towers);
  const [selected, setSelected] = React.useState<string | null>(null);
  const [clusterMode, setClusterMode] = React.useState(false);

  const cols = 8;
  const rows = Math.ceil(towers.length / cols);

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Map className="h-4 w-4 text-primary" />
          <CardTitle className="text-base">Enterprise Infrastructure Map</CardTitle>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-success" />
            <span className="text-[9px] text-muted-foreground">Healthy</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-warning" />
            <span className="text-[9px] text-muted-foreground">At Risk</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-destructive" />
            <span className="text-[9px] text-muted-foreground">Critical</span>
          </div>
          <div className="ml-1 flex items-center gap-1">
            <Drone className="h-3 w-3 text-primary" />
            <span className="text-[9px] text-muted-foreground">Drone</span>
          </div>
          <button
            onClick={() => setClusterMode(!clusterMode)}
            className={cn("ml-auto rounded px-1.5 py-0.5 text-[9px] font-medium transition-colors", clusterMode ? "bg-primary/10 text-primary" : "text-muted-foreground hover:bg-muted")}
          >
            Cluster
          </button>
        </div>
      </CardHeader>
      <CardContent>
        <div className="relative overflow-hidden rounded-xl border border-border/30 bg-gradient-to-b from-card/50 to-muted/30 p-4">
          <div className="absolute inset-0 opacity-[0.03]" style={{ backgroundImage: "radial-gradient(circle at 1px 1px, hsl(var(--foreground)) 1px, transparent 0)", backgroundSize: "20px 20px" }} />
          <div className="absolute right-3 top-3 flex items-center gap-1.5 rounded-full border border-border/30 bg-background/80 px-2 py-1 text-[9px] text-muted-foreground backdrop-blur-sm">
            <Crosshair className="h-2.5 w-2.5" />
            <span>Live · {towers.length} nodes</span>
          </div>

          <div className="relative" style={{ minHeight: "280px" }}>
            <div className="absolute inset-0 rounded-lg border border-dashed border-primary/10" />

            {missionRoutes.map((route, i) => {
              const fromTower = towers.find((t) => t.id === route.from);
              const toTower = towers.find((t) => t.id === route.to);
              if (!fromTower || !toTower) return null;
              const fromIdx = towers.indexOf(fromTower);
              const toIdx = towers.indexOf(toTower);
              const fromCol = fromIdx % cols;
              const fromRow = Math.floor(fromIdx / cols);
              const toCol = toIdx % cols;
              const toRow = Math.floor(toIdx / cols);
              return (
                <svg key={i} className="absolute inset-0 h-full w-full pointer-events-none" style={{ zIndex: 0 }}>
                  <line
                    x1={`${(fromCol + 0.5) * (100 / cols)}%`}
                    y1={`${(fromRow + 0.75) * (100 / rows)}%`}
                    x2={`${(toCol + 0.5) * (100 / cols)}%`}
                    y2={`${(toRow + 0.75) * (100 / rows)}%`}
                    stroke={route.active ? "hsl(var(--primary) / 0.3)" : "hsl(var(--border) / 0.2)"}
                    strokeWidth="1"
                    strokeDasharray={route.active ? "none" : "4 3"}
                  />
                </svg>
              );
            })}

            <div className="relative grid gap-3 z-10" style={{ gridTemplateColumns: `repeat(${cols}, 1fr)` }}>
              {towers.map((tower) => {
                const drone = dronePositions.find((d) => d.tower === tower.id);
                return (
                  <div
                    key={tower.id}
                    className={cn(
                      "group relative flex cursor-pointer flex-col items-center gap-1 rounded-lg border border-border/20 p-3 transition-all duration-200 hover:shadow-md",
                      selected === tower.id && "ring-2 ring-primary",
                      tower.drone && "border-primary/40",
                    )}
                    onClick={() => setSelected(selected === tower.id ? null : tower.id)}
                  >
                    <div className="relative">
                      <div className={cn("flex h-8 w-8 items-center justify-center rounded-full border-2 shadow-sm", riskColors[tower.risk] || riskColors.low)}>
                        <span className="text-[8px] font-bold text-white">{tower.id.split("-")[1]}</span>
                      </div>
                      {tower.drone && (
                        <div className="absolute -right-2 -top-2">
                          <div className="flex h-5 w-5 items-center justify-center rounded-full bg-primary text-[9px] text-primary-foreground shadow-lg shadow-primary/30 animate-agent-pulse">
                            <Drone className="h-3 w-3" />
                          </div>
                        </div>
                      )}
                    </div>
                    <span className="text-[8px] font-medium text-muted-foreground">{tower.id}</span>
                    <div className={cn("h-1.5 w-1.5 rounded-full", towerStatusColors[tower.status])} />

                    {selected === tower.id && (
                      <div className="absolute -bottom-1 left-1/2 z-20 w-32 -translate-x-1/2 translate-y-full rounded-lg border border-border/30 bg-card p-2.5 shadow-xl">
                        <div className="flex items-center justify-between mb-1">
                          <p className="text-[10px] font-semibold">{tower.name}</p>
                          <span className={cn("rounded-sm px-1 py-0.5 text-[7px] font-medium text-white", riskColors[tower.risk]?.split(" ")[0])}>{tower.risk}</span>
                        </div>
                        <div className="space-y-0.5">
                          <p className="text-[9px] text-muted-foreground">Health: <span className="font-medium text-foreground">{tower.health}%</span></p>
                          <div className="flex items-center gap-1">
                            <span className={cn("h-1.5 w-1.5 rounded-full", towerStatusColors[tower.status])} />
                            <span className="text-[9px] text-muted-foreground capitalize">{tower.status}</span>
                          </div>
                          {drone && (
                            <div className="flex items-center gap-1 text-[9px] text-primary">
                              <Drone className="h-2.5 w-2.5" />
                              <span>{drone.id} · {drone.progress}%</span>
                            </div>
                          )}
                        </div>
                        <div className="mt-1.5 border-t border-border/20 pt-1">
                          <button className="w-full rounded bg-primary/10 py-1 text-[8px] font-medium text-primary hover:bg-primary/20 transition-colors">
                            Open Digital Twin
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          <div className="mt-3 flex items-center justify-between border-t border-border/20 pt-2">
            <div className="flex items-center gap-2">
              <Route className="h-3 w-3 text-muted-foreground" />
              <span className="text-[9px] text-muted-foreground">{missionRoutes.filter((r) => r.active).length} active routes</span>
            </div>
            <div className="flex items-center gap-2">
              <Navigation className="h-3 w-3 text-muted-foreground" />
              <span className="text-[9px] text-muted-foreground">{dronePositions.length} drones airborne</span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
