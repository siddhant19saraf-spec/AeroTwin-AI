"use client";

import { RefreshCw, Layers, Activity, Clock, GitCompare, Lightbulb, Database, Cpu, Server, Wifi, WifiOff } from "lucide-react";
import { useState, useCallback } from "react";

import { BarChart } from "@/components/charts/bar-chart";
import { HealthGauge } from "@/components/charts/health-gauge";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/shared/card";
import { AssetExplorer } from "@/components/twin/asset-explorer";
import { TimelineViewer } from "@/components/twin/timeline-viewer";
import { VersionComparison } from "@/components/twin/version-comparison";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { useTwin } from "@/hooks/use-twin";
import { twinService } from "@/services/twin-service";

const towers = [
  { id: "TWR-0042", name: "Tower E-142" },
  { id: "TWR-0017", name: "Tower A-017" },
  { id: "TWR-0031", name: "Tower G-031" },
  { id: "TWR-0058", name: "Tower M-058" },
  { id: "TWR-0023", name: "Tower K-023" },
];

const recommendations = [
  { priority: "High", component: "Mechanical", action: "Schedule bearing replacement within 30 days", impact: "Prevents catastrophic failure" },
  { priority: "Medium", component: "Structural", action: "Monitor crack propagation weekly", impact: "Avoids structural degradation" },
  { priority: "Low", component: "Communication", action: "Realign antenna at next maintenance window", impact: "Improves signal strength" },
  { priority: "Low", component: "Electrical", action: "Replace frayed cable insulation", impact: "Prevents short circuit risk" },
];

export default function DigitalTwinPage() {
  const [selectedTower, setSelectedTower] = useState(towers[0]?.id ?? "TWR-0042");
  const [activeTab, setActiveTab] = useState("timeline");

  const {
    twin,
    health,
    risk,
    timeline,
    timelineTotal,
    versions,
    comparison,
    loading,
    syncing,
    error,
    wsConnected,
    sync,
    compareVersions,
  } = useTwin(selectedTower);

  const towerName = towers.find((t) => t.id === selectedTower)?.name ?? "Unknown";
  const healthScore = health?.overall_score ?? twin?.health_score ?? 78;
  const riskScore = risk?.risk_score ?? twin?.risk_score ?? 18;

  const componentScores = health?.components?.map((c) => ({
    label: c.name.charAt(0).toUpperCase() + c.name.slice(1),
    value: c.score,
    color: c.score >= 80 ? "#22c55e" : c.score >= 60 ? "#eab308" : "#f97316",
  })) ?? [
    { label: "Structural", value: 82, color: "#22c55e" },
    { label: "Electrical", value: 78, color: "#eab308" },
    { label: "Mechanical", value: 91, color: "#22c55e" },
    { label: "Environmental", value: 85, color: "#22c55e" },
    { label: "Communication", value: 74, color: "#f97316" },
  ];

  const handleTowerChange = useCallback(
    (e: React.ChangeEvent<HTMLSelectElement>) => {
      setSelectedTower(e.target.value);
    },
    [],
  );

  return (
    <div className="page-container stagger-children">
      <div className="page-header">
        <div>
          <h1 className="page-title">Digital Twin</h1>
          <p className="page-subtitle">Real-time virtual representation of tower assets</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            {wsConnected ? (
              <Wifi className="h-3.5 w-3.5 text-success" />
            ) : (
              <WifiOff className="h-3.5 w-3.5 text-destructive" />
            )}
            {wsConnected ? "Live" : "Offline"}
          </div>
          <select
            value={selectedTower}
            onChange={handleTowerChange}
            className="h-10 rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            {towers.map((t) => (
              <option key={t.id} value={t.id}>{t.name}</option>
            ))}
          </select>
          <Button onClick={sync} disabled={syncing}>
            <RefreshCw className={`mr-1.5 h-4 w-4 ${syncing ? "animate-spin" : ""}`} />
            {syncing ? "Syncing..." : "Sync Twin"}
          </Button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">{error}</div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-20">
          <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Health Score</CardTitle>
                <CardDescription>{towerName}</CardDescription>
              </CardHeader>
              <CardContent className="flex justify-center py-6">
                <HealthGauge value={healthScore} label="Overall Health" size="lg" />
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Risk Score</CardTitle>
                <CardDescription>{risk?.risk_level ?? "Unknown"} level</CardDescription>
              </CardHeader>
              <CardContent className="flex justify-center py-6">
                <HealthGauge value={riskScore} label="Risk Level" size="lg" />
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm">Twin Metadata</CardTitle>
                <CardDescription>Current state information</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  { label: "Version", value: `v${twin?.version ?? 1}`, icon: Layers },
                  { label: "Last Updated", value: twin?.created_at ? new Date(twin.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "N/A", icon: Clock },
                  { label: "Status", value: twin?.snapshot?.status ?? "Unknown", icon: Database },
                  { label: "Risk Level", value: risk?.risk_level ?? twin?.risk_level ?? "Unknown", icon: Cpu },
                  { label: "Defects", value: `${risk?.contributing_issues?.length ?? 0}`, icon: Server },
                ].map((item, i) => (
                  <div key={i} className="flex items-center gap-3">
                    <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
                      <item.icon className="h-4 w-4" />
                    </div>
                    <div className="flex flex-1 items-center justify-between">
                      <span className="text-xs text-muted-foreground">{item.label}</span>
                      <span className="text-sm font-medium">{item.value}</span>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
            <AssetExplorer />
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Component Health Breakdown</CardTitle>
              <CardDescription>Individual component scores across all systems</CardDescription>
            </CardHeader>
            <CardContent>
              <BarChart data={componentScores} height={220} />
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-0">
              <Tabs value={activeTab} onValueChange={setActiveTab}>
                <TabsList className="w-full justify-start rounded-none border-b bg-transparent p-0">
                  <TabsTrigger value="timeline" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary">
                    <Clock className="mr-1.5 h-4 w-4" />
                    Timeline
                  </TabsTrigger>
                  <TabsTrigger value="inspections" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary">
                    <Activity className="mr-1.5 h-4 w-4" />
                    Inspection History
                  </TabsTrigger>
                  <TabsTrigger value="comparison" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary">
                    <GitCompare className="mr-1.5 h-4 w-4" />
                    Comparison
                  </TabsTrigger>
                  <TabsTrigger value="recommendations" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary">
                    <Lightbulb className="mr-1.5 h-4 w-4" />
                    AI Recommendations
                  </TabsTrigger>
                </TabsList>

                <TabsContent value="timeline" className="p-0">
                  <TimelineViewer
                    entries={timeline}
                    total={timelineTotal}
                    loading={loading}
                    onLoadMore={() => twinService.getTimeline(selectedTower, undefined, 1, timeline.length + 20)}
                  />
                </TabsContent>

                <TabsContent value="inspections" className="p-6">
                  <TimelineViewer
                    entries={timeline.filter((e) => e.event_type === "inspection_completed" || e.event_type === "defect_detected")}
                    total={timeline.filter((e) => e.event_type === "inspection_completed" || e.event_type === "defect_detected").length}
                  />
                </TabsContent>

                <TabsContent value="comparison" className="p-6">
                  <VersionComparison
                    versions={versions.map((v) => ({ version: v.version, health_score: v.health_score, created_at: v.created_at }))}
                    onCompare={compareVersions}
                  />
                  {comparison && (
                    <div className="mt-4 space-y-2">
                      <p className="text-sm font-medium">Changed Values</p>
                      {comparison.changed_values && Object.keys(comparison.changed_values as Record<string, unknown>).length > 0 ? (
                        Object.entries(comparison.changed_values as Record<string, { from: unknown; to: unknown }>).map(([key, val]) => (
                          <div key={key} className="flex items-center gap-2 text-xs">
                            <span className="font-medium">{key}:</span>
                            <span className="text-muted-foreground">{JSON.stringify(val.from)}</span>
                            <span className="text-muted-foreground">→</span>
                            <span>{JSON.stringify(val.to)}</span>
                          </div>
                        ))
                      ) : (
                        <p className="text-xs text-muted-foreground">No field-level changes detected</p>
                      )}
                    </div>
                  )}
                </TabsContent>

                <TabsContent value="recommendations" className="p-6">
                  <div className="space-y-4">
                    {risk?.top_risks?.map((r, i) => (
                      <div key={i} className="rounded-lg border p-4 transition-colors hover:bg-muted/20">
                        <div className="flex items-start gap-3">
                          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-warning/10 text-warning">
                            <Lightbulb className="h-4 w-4" />
                          </div>
                          <div className="min-w-0 flex-1">
                            <p className="text-sm text-muted-foreground">{r}</p>
                          </div>
                        </div>
                      </div>
                    ))}
                    {(!risk?.top_risks || risk.top_risks.length === 0) && recommendations.map((rec, i) => (
                      <div key={i} className="rounded-lg border p-4 transition-colors hover:bg-muted/20">
                        <div className="flex items-start gap-3">
                          <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                            rec.priority === "High" ? "bg-destructive/10 text-destructive" :
                            rec.priority === "Medium" ? "bg-warning/10 text-warning" :
                            "bg-primary/10 text-primary"
                          }`}>
                            <Lightbulb className="h-4 w-4" />
                          </div>
                          <div className="min-w-0 flex-1">
                            <div className="flex items-center gap-2">
                              <span className="text-sm font-medium">{rec.component}</span>
                              <Badge variant={rec.priority === "High" ? "destructive" : rec.priority === "Medium" ? "warning" : "success"}>
                                {rec.priority}
                              </Badge>
                            </div>
                            <p className="mt-1 text-sm text-muted-foreground">{rec.action}</p>
                            <p className="mt-0.5 text-xs text-muted-foreground/60">Impact: {rec.impact}</p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </TabsContent>
              </Tabs>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}


