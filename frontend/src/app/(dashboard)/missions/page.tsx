"use client";

import { Plus, Navigation, CalendarCheck, CheckCircle2, XCircle, Filter, Search } from "lucide-react";
import { useState } from "react";

import { KpiCard } from "@/components/charts/kpi-card";
import { DataTable } from "@/components/shared/data-table";
import { StatusBadge } from "@/components/shared/status-badge";
import { formatDate } from "@/lib/utils";

interface MissionRow {
  id: string;
  name: string;
  tower: string;
  status: string;
  drone: string;
  scheduled: string;
  duration: string;
}

const MOCK_MISSIONS: MissionRow[] = [
  { id: "MSN-001", name: "Alpha Structure Scan", tower: "TWR-A001", status: "completed", drone: "DJI M300", scheduled: "2026-03-15T08:00:00", duration: "45 min" },
  { id: "MSN-002", name: "Beta Thermal Inspection", tower: "TWR-B012", status: "in_progress", drone: "Autel EVO II", scheduled: "2026-03-15T09:30:00", duration: "60 min" },
  { id: "MSN-003", name: "Gamma Corrosion Check", tower: "TWR-C023", status: "scheduled", drone: "DJI M300", scheduled: "2026-03-16T07:00:00", duration: "50 min" },
  { id: "MSN-004", name: "Delta Bolt Torque Audit", tower: "TWR-D034", status: "draft", drone: "Skydio X2", scheduled: "2026-03-17T10:00:00", duration: "30 min" },
  { id: "MSN-005", name: "Epsilon Wiring Survey", tower: "TWR-E045", status: "failed", drone: "DJI M300", scheduled: "2026-03-14T11:00:00", duration: "40 min" },
  { id: "MSN-006", name: "Zeta Structural Load", tower: "TWR-F056", status: "completed", drone: "Autel EVO II", scheduled: "2026-03-14T08:30:00", duration: "55 min" },
  { id: "MSN-007", name: "Eta Paint Condition", tower: "TWR-G067", status: "scheduled", drone: "DJI M300", scheduled: "2026-03-18T09:00:00", duration: "35 min" },
  { id: "MSN-008", name: "Theta Antenna Check", tower: "TWR-H078", status: "completed", drone: "Skydio X2", scheduled: "2026-03-13T07:45:00", duration: "25 min" },
  { id: "MSN-009", name: "Iota Guy Wire Tension", tower: "TWR-I089", status: "scheduled", drone: "DJI M300", scheduled: "2026-03-19T10:30:00", duration: "50 min" },
  { id: "MSN-010", name: "Kappa Lightning Audit", tower: "TWR-K100", status: "draft", drone: "Autel EVO II", scheduled: "2026-03-20T08:00:00", duration: "40 min" },
  { id: "MSN-011", name: "Lambda Foundation Check", tower: "TWR-L111", status: "in_progress", drone: "DJI M300", scheduled: "2026-03-15T13:00:00", duration: "60 min" },
  { id: "MSN-012", name: "Mu Corrosion Survey", tower: "TWR-M122", status: "scheduled", drone: "Skydio X2", scheduled: "2026-03-21T07:30:00", duration: "45 min" },
  { id: "MSN-013", name: "Nu Cable Inspection", tower: "TWR-N133", status: "completed", drone: "DJI M300", scheduled: "2026-03-12T09:15:00", duration: "30 min" },
  { id: "MSN-014", name: "Xi Obstruction Check", tower: "TWR-X144", status: "failed", drone: "Autel EVO II", scheduled: "2026-03-14T14:00:00", duration: "20 min" },
  { id: "MSN-015", name: "Omicron RF Sweep", tower: "TWR-O155", status: "scheduled", drone: "DJI M300", scheduled: "2026-03-22T11:00:00", duration: "55 min" },
  { id: "MSN-016", name: "Pi Ice Load Survey", tower: "TWR-P166", status: "draft", drone: "Skydio X2", scheduled: "2026-03-23T08:30:00", duration: "40 min" },
  { id: "MSN-017", name: "Rho Coating Check", tower: "TWR-R177", status: "completed", drone: "DJI M300", scheduled: "2026-03-11T10:00:00", duration: "35 min" },
  { id: "MSN-018", name: "Sigma Seismic Scan", tower: "TWR-S188", status: "scheduled", drone: "Autel EVO II", scheduled: "2026-03-24T09:45:00", duration: "50 min" },
  { id: "MSN-019", name: "Tau Wildlife Survey", tower: "TWR-T199", status: "in_progress", drone: "DJI M300", scheduled: "2026-03-15T15:30:00", duration: "30 min" },
  { id: "MSN-020", name: "Upsilon Ice Audit", tower: "TWR-U200", status: "completed", drone: "Skydio X2", scheduled: "2026-03-10T08:00:00", duration: "45 min" },
];

const STATUSES = ["All", "completed", "in_progress", "scheduled", "draft", "failed"];
const DRONES = ["All", "DJI M300", "Autel EVO II", "Skydio X2"];

export default function MissionsPage() {
  const [statusFilter, setStatusFilter] = useState("All");
  const [droneFilter, setDroneFilter] = useState("All");
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedMission, setSelectedMission] = useState<MissionRow | null>(null);

  const filtered = MOCK_MISSIONS.filter((m) => {
    if (statusFilter !== "All" && m.status !== statusFilter) return false;
    if (droneFilter !== "All" && m.drone !== droneFilter) return false;
    if (searchQuery && !m.name.toLowerCase().includes(searchQuery.toLowerCase()) && !m.tower.toLowerCase().includes(searchQuery.toLowerCase())) return false;
    return true;
  });

  const activeMissions = MOCK_MISSIONS.filter((m) => m.status === "in_progress").length;
  const scheduledCount = MOCK_MISSIONS.filter((m) => m.status === "scheduled").length;
  const completedToday = MOCK_MISSIONS.filter((m) => m.status === "completed" && m.scheduled.startsWith("2026-03-15")).length;
  const failedCount = MOCK_MISSIONS.filter((m) => m.status === "failed").length;

  const columns = [
    { key: "id", header: "ID", sortable: true },
    { key: "name", header: "Name", sortable: true },
    { key: "tower", header: "Tower", sortable: true },
    {
      key: "status",
      header: "Status",
      render: (_: unknown, row: Record<string, unknown>) => <StatusBadge status={String(row.status)} />,
    },
    { key: "drone", header: "Drone", sortable: true },
    {
      key: "scheduled",
      header: "Scheduled",
      sortable: true,
      render: (_: unknown, row: Record<string, unknown>) => formatDate(String(row.scheduled)),
    },
    { key: "duration", header: "Duration", sortable: true },
    {
      key: "actions",
      header: "Actions",
      render: (_: unknown, row: Record<string, unknown>) => (
        <button
          onClick={(e) => {
            e.stopPropagation();
            const found = MOCK_MISSIONS.find((m) => m.id === row.id);
            if (found) setSelectedMission(found);
          }}
          className="rounded-md bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary transition-colors hover:bg-primary/20"
        >
          View
        </button>
      ),
    },
  ];

  return (
    <div className="page-container">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="page-header mb-0">
          <h1 className="page-title">Mission Planner</h1>
          <p className="page-subtitle">Plan, schedule, and monitor drone inspection missions.</p>
        </div>
        <button className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-all hover:bg-primary/90">
          <Plus className="h-4 w-4" />
          New Mission
        </button>
      </div>

      <div className="grid-kpi stagger-children">
        <KpiCard
          title="Active Missions"
          value={activeMissions}
          icon={<Navigation className="h-5 w-5" />}
          description="Currently in progress"
          variant="warning"
        />
        <KpiCard
          title="Scheduled"
          value={scheduledCount}
          icon={<CalendarCheck className="h-5 w-5" />}
          description="Upcoming missions"
        />
        <KpiCard
          title="Completed Today"
          value={completedToday}
          icon={<CheckCircle2 className="h-5 w-5" />}
          description="Missions finished today"
          variant="success"
        />
        <KpiCard
          title="Failed"
          value={failedCount}
          icon={<XCircle className="h-5 w-5" />}
          description="Missions with errors"
          variant="danger"
        />
      </div>

      <div className="glass-card p-4">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by mission name or tower..."
              className="w-full rounded-lg border border-border bg-background py-2 pl-9 pr-3 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
            />
          </div>
          <div className="flex items-center gap-2">
            <Filter className="h-4 w-4 text-muted-foreground" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
            >
              {STATUSES.map((s) => (
                <option key={s} value={s}>{s === "All" ? "All Statuses" : s.replace(/_/g, " ")}</option>
              ))}
            </select>
            <select
              value={droneFilter}
              onChange={(e) => setDroneFilter(e.target.value)}
              className="rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
            >
              {DRONES.map((d) => (
                <option key={d} value={d}>{d === "All" ? "All Drones" : d}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <DataTable
        columns={columns}
        data={filtered as unknown as Record<string, unknown>[]}
        onRowClick={(row) => {
          const found = MOCK_MISSIONS.find((m) => m.id === row.id);
          if (found) setSelectedMission(found);
        }}
        pageSize={10}
      />

      {selectedMission && (
        <div className="glass-card animate-scale-in p-5">
          <div className="section-header">
            <h2 className="section-title">Mission Detail: {selectedMission.id}</h2>
            <button
              onClick={() => setSelectedMission(null)}
              className="rounded-md border border-border px-3 py-1 text-xs font-medium transition-colors hover:bg-muted/50"
            >
              Close
            </button>
          </div>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <div>
              <p className="text-xs text-muted-foreground">Name</p>
              <p className="text-sm font-medium">{selectedMission.name}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Tower</p>
              <p className="text-sm font-medium">{selectedMission.tower}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Status</p>
              <StatusBadge status={selectedMission.status} />
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Drone</p>
              <p className="text-sm font-medium">{selectedMission.drone}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Scheduled</p>
              <p className="text-sm font-medium">{formatDate(selectedMission.scheduled)}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Duration</p>
              <p className="text-sm font-medium">{selectedMission.duration}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
