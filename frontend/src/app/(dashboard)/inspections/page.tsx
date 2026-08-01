"use client";

import {
  Plus,
  Search,
  ClipboardCheck,
  CheckCircle2,
  Clock,
  XCircle,
  AlertTriangle,
  Calendar,
  Building2,
  Eye,
} from "lucide-react";
import { useState } from "react";

import { DataTable } from "@/components/shared/data-table";
import { MetricTile } from "@/components/shared/metric-tile";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

type InspectionStatus = "pending" | "processing" | "completed" | "failed" | "review_required";
type Severity = "low" | "medium" | "high" | "critical";

interface InspectionRow {
  id: string;
  date: string;
  tower: string;
  status: InspectionStatus;
  severity: Severity;
  defects: number;
  duration: string;
}

const severities: Severity[] = ["low", "medium", "high", "critical"];
const statuses: InspectionStatus[] = ["pending", "processing", "completed", "failed", "review_required"];
const towers = ["A12", "B07", "C19", "D03", "E05", "F11", "G08", "H02", "I15", "J21"];

function randomItem<T>(arr: T[]): T {
  return arr[Math.floor(Math.random() * arr.length)];
}

function randomDate(daysBack: number): string {
  const d = new Date(Date.now() - Math.random() * daysBack * 86400000);
  return d.toISOString();
}

const mockInspections: InspectionRow[] = Array.from({ length: 30 }, (_, i) => ({
  id: `INS-${String(i + 1).padStart(3, "0")}`,
  date: randomDate(90),
  tower: randomItem(towers),
  status: randomItem(statuses),
  severity: randomItem(severities),
  defects: Math.floor(Math.random() * 20),
  duration: `${Math.floor(Math.random() * 60) + 5}m ${Math.floor(Math.random() * 60)}s`,
}));

export default function InspectionsPage() {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [severityFilter, setSeverityFilter] = useState<string>("all");
  const [selectedInspection, setSelectedInspection] = useState<Record<string, unknown> | null>(null);

  const stats = {
    total: mockInspections.length,
    completedToday: mockInspections.filter((i) => {
      const today = new Date().toDateString();
      return i.status === "completed" && new Date(i.date).toDateString() === today;
    }).length,
    inProgress: mockInspections.filter((i) => i.status === "processing").length,
    failed: mockInspections.filter((i) => i.status === "failed").length,
  };

  const filtered = mockInspections.filter((row) => {
    const matchesSearch = row.tower.toLowerCase().includes(search.toLowerCase()) || row.id.toLowerCase().includes(search.toLowerCase());
    const matchesStatus = statusFilter === "all" || row.status === statusFilter;
    const matchesSeverity = severityFilter === "all" || row.severity === severityFilter;
    return matchesSearch && matchesStatus && matchesSeverity;
  });

  const columns = [
    { key: "id", header: "ID", sortable: true },
    {
      key: "date",
      header: "Date",
      sortable: true,
      render: (v: unknown) => new Date(String(v)).toLocaleDateString(),
    },
    { key: "tower", header: "Tower", sortable: true },
    {
      key: "status",
      header: "Status",
      sortable: true,
      render: (v: unknown) => <StatusBadge status={String(v)} />,
    },
    {
      key: "severity",
      header: "Severity",
      sortable: true,
      render: (v: unknown) => {
        const sev = String(v);
        return (
          <span className={cn(
            "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium",
            sev === "critical" && "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400",
            sev === "high" && "bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400",
            sev === "medium" && "bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400",
            sev === "low" && "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400",
          )}>
            <AlertTriangle className="h-3 w-3" />
            {sev}
          </span>
        );
      },
    },
    { key: "defects", header: "Defects", sortable: true },
    { key: "duration", header: "Duration", sortable: true },
    {
      key: "actions",
      header: "",
      render: (_: unknown, row: Record<string, unknown>) => (
        <Button
          variant="ghost"
          size="sm"
          onClick={(e) => {
            e.stopPropagation();
            setSelectedInspection(row);
          }}
        >
          <Eye className="h-4 w-4" />
        </Button>
      ),
    },
  ];

  return (
    <div className="page-container space-y-6 p-6">
      <PageHeader
        title="Inspection Center"
        actions={
          <Button>
            <Plus className="mr-2 h-4 w-4" />
            New Inspection
          </Button>
        }
      />

      <div className="grid-kpi grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricTile label="Total Inspections" value={stats.total} icon={<ClipboardCheck className="h-4 w-4" />} />
        <MetricTile label="Completed Today" value={stats.completedToday} icon={<CheckCircle2 className="h-4 w-4" />} trend={12} />
        <MetricTile label="In Progress" value={stats.inProgress} icon={<Clock className="h-4 w-4" />} />
        <MetricTile label="Failed" value={stats.failed} icon={<XCircle className="h-4 w-4" />} trend={-5} />
      </div>

      <div className="glass-card p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              placeholder="Search by tower or ID..."
              className="pl-9"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="h-10 rounded-md border border-input bg-background px-3 py-2 text-sm"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="all">All Statuses</option>
            {statuses.map((s) => <option key={s} value={s}>{s.replace(/_/g, " ")}</option>)}
          </select>
          <select
            className="h-10 rounded-md border border-input bg-background px-3 py-2 text-sm"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
          >
            <option value="all">All Severities</option>
            {severities.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <Button variant="outline" size="sm">
            <Calendar className="mr-2 h-4 w-4" />
            Date Range
          </Button>
        </div>
      </div>

      <DataTable
        columns={columns}
        data={filtered as unknown as Record<string, unknown>[]}
        pageSize={10}
        onRowClick={(row) => setSelectedInspection(row)}
      />

      {selectedInspection && (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/40 sm:items-center" onClick={() => setSelectedInspection(null)}>
          <div className="glass-card w-full max-w-lg rounded-t-xl p-6 sm:rounded-xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold">{String(selectedInspection.id)}</h3>
              <StatusBadge status={String(selectedInspection.status)} />
            </div>
            <div className="space-y-3 text-sm">
              <div className="flex items-center gap-2 text-muted-foreground">
                <Building2 className="h-4 w-4" />
                <span>Tower {String(selectedInspection.tower)}</span>
              </div>
              <div className="flex items-center gap-2 text-muted-foreground">
                <Calendar className="h-4 w-4" />
                <span>{new Date(String(selectedInspection.date)).toLocaleString()}</span>
              </div>
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-warning" />
                <span className="font-medium capitalize">{String(selectedInspection.severity)} Severity</span>
              </div>
              <p className="text-muted-foreground">Defects found: {String(selectedInspection.defects)}</p>
              <p className="text-muted-foreground">Duration: {String(selectedInspection.duration)}</p>
            </div>
            <div className="mt-4 flex gap-2">
              <Button size="sm" className="flex-1" onClick={() => setSelectedInspection(null)}>Close</Button>
              <Button size="sm" variant="outline" className="flex-1">View Full Report</Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
