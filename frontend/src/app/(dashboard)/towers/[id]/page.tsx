"use client";

import { ArrowLeft, MapPin, Cloud, Activity, ShieldAlert, Wrench, Clock, Calendar } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { HealthGauge } from "@/components/charts/health-gauge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";


const towerData = {
  id: "TWR-0042",
  name: "Tower E-142",
  type: "lattice",
  region: "Southeast",
  height: 85,
  status: "active" as const,
  healthScore: 78,
  riskScore: 32,
  latitude: 34.0522,
  longitude: -118.2437,
  installedAt: "2018-03-15",
  owner: "AeroTwin Corp",
  twinVersion: 12,
  lastInspection: "2026-07-18",
  components: {
    structural: 72,
    electrical: 85,
    mechanical: 68,
    environmental: 90,
    communication: 76,
  },
};

const defects = [
  { id: "D-001", component: "Structural", severity: "high", description: "Minor crack detected on main beam", status: "open", date: "2026-07-20" },
  { id: "D-002", component: "Mechanical", severity: "medium", description: "Bolt corrosion on joint assembly", status: "acknowledged", date: "2026-07-18" },
  { id: "D-003", component: "Electrical", severity: "low", description: "Frayed cable insulation detected", status: "resolved", date: "2026-07-15" },
  { id: "D-004", component: "Structural", severity: "critical", description: "Foundation settlement observed", status: "open", date: "2026-07-22" },
  { id: "D-005", component: "Communication", severity: "medium", description: "Antenna alignment off by 2.3 deg", status: "open", date: "2026-07-21" },
];

const inspections = [
  { id: "I-001", date: "2026-07-18", type: "Routine", status: "completed", defects: 3, score: 78 },
  { id: "I-002", date: "2026-06-10", type: "Structural", status: "completed", defects: 2, score: 82 },
  { id: "I-003", date: "2026-04-22", type: "Emergency", status: "completed", defects: 5, score: 65 },
  { id: "I-004", date: "2026-02-15", type: "Routine", status: "completed", defects: 1, score: 91 },
  { id: "I-005", date: "2025-12-01", type: "Compliance", status: "completed", defects: 4, score: 76 },
];

const timeline = [
  { id: "T-001", date: "2026-07-22", event: "Critical defect flagged", detail: "Foundation settlement detected by Vision Agent" },
  { id: "T-002", date: "2026-07-18", event: "Routine inspection completed", detail: "3 defects found, health score 78" },
  { id: "T-003", date: "2026-07-15", event: "Digital twin updated", detail: "Version bumped to 12" },
  { id: "T-004", date: "2026-07-10", event: "Predictive analysis run", detail: "RUL estimated at 186 days for structural" },
  { id: "T-005", date: "2026-06-28", event: "Weather alert received", detail: "High wind warning - tower status monitored" },
  { id: "T-006", date: "2026-06-10", event: "Structural inspection completed", detail: "2 defects found, health score 82" },
];

const predictions = [
  { component: "Structural", rul: "186 days", risk: "Medium", confidence: 87, nextDate: "2027-01-28" },
  { component: "Electrical", rul: "342 days", risk: "Low", confidence: 93, nextDate: "2027-07-02" },
  { component: "Mechanical", rul: "94 days", risk: "High", confidence: 81, nextDate: "2026-10-27" },
  { component: "Environmental", rul: "521 days", risk: "Low", confidence: 95, nextDate: "2027-12-28" },
  { component: "Communication", rul: "267 days", risk: "Low", confidence: 89, nextDate: "2027-04-19" },
];

const severityBadge = (s: string) =>
  s === "critical" ? "bg-destructive/10 text-destructive" :
  s === "high" ? "bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400" :
  s === "medium" ? "bg-warning/10 text-warning" :
  "bg-success/10 text-success";

export default function TowerDetailPage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState("defects");

  return (
    <div className="page-container stagger-children">
      <div className="mb-6">
        <Button variant="ghost" size="sm" onClick={() => router.push("/towers")}>
          <ArrowLeft className="mr-1.5 h-4 w-4" />
          Back to Fleet
        </Button>
      </div>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="page-title">{towerData.name}</h1>
            <Badge variant={towerData.status === "active" ? "success" : "secondary"}>
              {towerData.status.replace("_", " ")}
            </Badge>
          </div>
          <p className="page-subtitle mt-1">
            {towerData.type} &middot; {towerData.region} &middot; {towerData.height}m &middot; Installed {towerData.installedAt}
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm">
            <Activity className="mr-1.5 h-4 w-4" />
            Run Inspection
          </Button>
          <Button variant="outline" size="sm">
            <Wrench className="mr-1.5 h-4 w-4" />
            Schedule Maintenance
          </Button>
          <Button size="sm">
            <MapPin className="mr-1.5 h-4 w-4" />
            View on Map
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Tower Information</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-4 text-sm">
                {[
                  { label: "Tower ID", value: towerData.id },
                  { label: "Type", value: towerData.type.charAt(0).toUpperCase() + towerData.type.slice(1) },
                  { label: "Region", value: towerData.region },
                  { label: "Height", value: `${towerData.height}m` },
                  { label: "Owner", value: towerData.owner },
                  { label: "Twin Version", value: `v${towerData.twinVersion}` },
                  { label: "Installed", value: towerData.installedAt },
                  { label: "Last Inspection", value: towerData.lastInspection },
                ].map((item, i) => (
                  <div key={i} className="flex flex-col">
                    <span className="text-xs text-muted-foreground">{item.label}</span>
                    <span className="font-medium">{item.value}</span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          <div className="grid grid-cols-2 gap-4">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Health Score</CardTitle>
              </CardHeader>
              <CardContent className="flex justify-center">
                <HealthGauge value={towerData.healthScore} label="Overall Health" size="md" />
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Risk Assessment</CardTitle>
              </CardHeader>
              <CardContent className="flex justify-center">
                <HealthGauge value={100 - towerData.riskScore} label="Risk Inverted" size="md" />
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Component Health Breakdown</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {Object.entries(towerData.components).map(([key, value]) => (
                <div key={key}>
                  <div className="mb-1 flex items-center justify-between text-sm">
                    <span className="capitalize">{key}</span>
                    <span className={`text-xs font-medium ${
                      value >= 75 ? "text-success" : value >= 50 ? "text-warning" : "text-destructive"
                    }`}>{value}%</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-muted">
                    <div
                      className={`h-full rounded-full transition-all ${
                        value >= 75 ? "bg-success" : value >= 50 ? "bg-warning" : "bg-destructive"
                      }`}
                      style={{ width: `${value}%` }}
                    />
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Location</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex h-48 items-center justify-center rounded-lg bg-muted">
                <div className="text-center">
                  <MapPin className="mx-auto h-8 w-8 text-muted-foreground" />
                  <p className="mt-2 text-sm text-muted-foreground">Map placeholder</p>
                  <p className="text-xs text-muted-foreground">{towerData.latitude}, {towerData.longitude}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Weather</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex items-center gap-4">
                <Cloud className="h-10 w-10 text-muted-foreground" />
                <div>
                  <p className="text-2xl font-bold">24&deg;C</p>
                  <p className="text-sm text-muted-foreground">Partly Cloudy</p>
                </div>
                <div className="ml-auto space-y-1 text-xs text-muted-foreground">
                  <p>Humidity: 62%</p>
                  <p>Wind: 12 km/h</p>
                  <p>Visibility: 10 km</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Risk Summary</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {[
                { factor: "Structural integrity", level: "Moderate", score: 32 },
                { factor: "Corrosion rate", level: "Low", score: 18 },
                { factor: "Weather exposure", level: "Low", score: 22 },
                { factor: "Fatigue accumulation", level: "Moderate", score: 45 },
                { factor: "Electrical degradation", level: "Low", score: 15 },
              ].map((risk, i) => (
                <div key={i} className="flex items-center justify-between border-b border-border/30 pb-2 last:border-0 last:pb-0">
                  <div>
                    <p className="text-sm font-medium">{risk.factor}</p>
                    <p className="text-xs text-muted-foreground">{risk.level} risk</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="h-2 w-12 overflow-hidden rounded-full bg-muted">
                      <div
                        className={`h-full rounded-full ${
                          risk.score >= 40 ? "bg-destructive" : risk.score >= 20 ? "bg-warning" : "bg-success"
                        }`}
                        style={{ width: `${risk.score}%` }}
                      />
                    </div>
                    <span className="text-xs font-medium">{risk.score}%</span>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>

      <Card className="mt-6">
        <CardContent className="p-0">
          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <TabsList className="w-full justify-start rounded-none border-b bg-transparent p-0">
              <TabsTrigger value="defects" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary">
                <ShieldAlert className="mr-1.5 h-4 w-4" />
                Defects ({defects.length})
              </TabsTrigger>
              <TabsTrigger value="inspections" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary">
                <Activity className="mr-1.5 h-4 w-4" />
                Inspection History
              </TabsTrigger>
              <TabsTrigger value="timeline" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary">
                <Clock className="mr-1.5 h-4 w-4" />
                Timeline
              </TabsTrigger>
              <TabsTrigger value="predictions" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary">
                <Calendar className="mr-1.5 h-4 w-4" />
                Predictions
              </TabsTrigger>
            </TabsList>

            <TabsContent value="defects" className="p-6">
              {defects.length === 0 ? (
                <p className="text-sm text-muted-foreground">No defects found.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-border/50">
                        <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">ID</th>
                        <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Component</th>
                        <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Severity</th>
                        <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Description</th>
                        <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Status</th>
                        <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Date</th>
                      </tr>
                    </thead>
                    <tbody>
                      {defects.map((d) => (
                        <tr key={d.id} className="border-b border-border/30 transition-colors last:border-0 hover:bg-muted/30">
                          <td className="px-4 py-3 font-medium">{d.id}</td>
                          <td className="px-4 py-3">{d.component}</td>
                          <td className="px-4 py-3">
                            <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-medium capitalize ${severityBadge(d.severity)}`}>
                              {d.severity}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-muted-foreground">{d.description}</td>
                          <td className="px-4 py-3">
                            <Badge variant={d.status === "open" ? "destructive" : d.status === "acknowledged" ? "warning" : "success"}>
                              {d.status.replace("_", " ")}
                            </Badge>
                          </td>
                          <td className="px-4 py-3 text-muted-foreground">{d.date}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </TabsContent>

            <TabsContent value="inspections" className="p-6">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-border/50">
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">ID</th>
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Date</th>
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Type</th>
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Status</th>
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Defects</th>
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {inspections.map((ins) => (
                      <tr key={ins.id} className="border-b border-border/30 transition-colors last:border-0 hover:bg-muted/30">
                        <td className="px-4 py-3 font-medium">{ins.id}</td>
                        <td className="px-4 py-3">{ins.date}</td>
                        <td className="px-4 py-3">{ins.type}</td>
                        <td className="px-4 py-3">
                          <Badge variant={ins.status === "completed" ? "success" : "secondary"}>
                            {ins.status}
                          </Badge>
                        </td>
                        <td className="px-4 py-3">{ins.defects}</td>
                        <td className="px-4 py-3">
                          <span className={`font-medium ${ins.score >= 80 ? "text-success" : ins.score >= 60 ? "text-warning" : "text-destructive"}`}>
                            {ins.score}%
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </TabsContent>

            <TabsContent value="timeline" className="p-6">
              <div className="space-y-0">
                {timeline.map((event, i) => (
                  <div key={event.id} className="relative flex gap-4 pb-6 last:pb-0">
                    <div className="flex flex-col items-center">
                      <div className={`z-10 h-2.5 w-2.5 rounded-full ${
                        event.event.includes("critical") || event.event.includes("alert")
                          ? "bg-destructive shadow-[0_0_8px] shadow-destructive/50"
                          : event.event.includes("inspection")
                          ? "bg-primary shadow-[0_0_8px] shadow-primary/50"
                          : "bg-muted-foreground"
                      }`} />
                      {i < timeline.length - 1 && <div className="mt-0.5 h-full w-px bg-border" />}
                    </div>
                    <div className="flex-1 pb-2">
                      <p className="text-sm font-medium">{event.event}</p>
                      <p className="mt-0.5 text-xs text-muted-foreground">{event.detail}</p>
                      <p className="mt-1 text-[10px] text-muted-foreground/60">{event.date}</p>
                    </div>
                  </div>
                ))}
              </div>
            </TabsContent>

            <TabsContent value="predictions" className="p-6">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-border/50">
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Component</th>
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">RUL</th>
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Risk</th>
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Confidence</th>
                      <th className="px-4 py-3 text-xs font-semibold uppercase text-muted-foreground">Next Maintenance</th>
                    </tr>
                  </thead>
                  <tbody>
                    {predictions.map((pred, i) => (
                      <tr key={i} className="border-b border-border/30 transition-colors last:border-0 hover:bg-muted/30">
                        <td className="px-4 py-3 font-medium">{pred.component}</td>
                        <td className="px-4 py-3">{pred.rul}</td>
                        <td className="px-4 py-3">
                          <Badge variant={pred.risk === "High" ? "destructive" : pred.risk === "Medium" ? "warning" : "success"}>
                            {pred.risk}
                          </Badge>
                        </td>
                        <td className="px-4 py-3">{pred.confidence}%</td>
                        <td className="px-4 py-3 text-muted-foreground">{pred.nextDate}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>
    </div>
  );
}
