"use client";

import { Building2, Plus, Search, Wrench, XCircle, Activity } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState, useMemo } from "react";

import { Card, CardContent } from "@/components/shared/card";
import { DataTable } from "@/components/shared/data-table";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";


const mockTowers = Array.from({ length: 50 }, (_, i) => {
  const regions = ["Northeast", "Southeast", "Midwest", "Southwest", "Pacific", "Mountain"];
  const types = ["monopole", "lattice", "guyed", "rooftop", "camouflaged"];
  const statuses: Array<"active" | "inactive" | "under_maintenance" | "decommissioned"> = ["active", "inactive", "under_maintenance", "decommissioned"];
  const statusWeights = [0.6, 0.1, 0.2, 0.1];
  const rand = Math.random();
  let statusIdx = 0;
  let cum = 0;
  for (let j = 0; j < statusWeights.length; j++) {
    cum += statusWeights[j];
    if (rand <= cum) { statusIdx = j; break; }
  }

  const healthScore = statuses[statusIdx] === "active" ? 70 + Math.floor(Math.random() * 25) :
    statuses[statusIdx] === "under_maintenance" ? 40 + Math.floor(Math.random() * 25) :
    statuses[statusIdx] === "decommissioned" ? Math.floor(Math.random() * 20) : 50 + Math.floor(Math.random() * 30);

  const daysSinceInspection = Math.floor(Math.random() * 180);
  const lastInspection = new Date(Date.now() - daysSinceInspection * 86400000);

  return {
    id: `TWR-${String(i + 1).padStart(4, "0")}`,
    name: `Tower ${String.fromCharCode(65 + (i % 26))}-${100 + i}`,
    type: types[i % types.length],
    region: regions[i % regions.length],
    height: 30 + Math.floor(Math.random() * 70),
    status: statuses[statusIdx],
    healthScore,
    lastInspection: lastInspection.toISOString().split("T")[0],
  };
});

const typeLabels: Record<string, string> = {
  monopole: "Monopole", lattice: "Lattice", guyed: "Guyed", rooftop: "Rooftop", camouflaged: "Camouflaged",
};

export default function TowersPage() {
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [regionFilter, setRegionFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [typeFilter, setTypeFilter] = useState("all");

  const regions = useMemo(() => [...new Set(mockTowers.map((t) => t.region))], []);

  const filtered = useMemo(() => {
    return mockTowers.filter((t) => {
      if (search && !t.name.toLowerCase().includes(search.toLowerCase())) return false;
      if (regionFilter !== "all" && t.region !== regionFilter) return false;
      if (statusFilter !== "all" && t.status !== statusFilter) return false;
      if (typeFilter !== "all" && t.type !== typeFilter) return false;
      return true;
    });
  }, [search, regionFilter, statusFilter, typeFilter]);

  const stats = useMemo(() => ({
    total: mockTowers.length,
    active: mockTowers.filter((t) => t.status === "active").length,
    maintenance: mockTowers.filter((t) => t.status === "under_maintenance").length,
    decommissioned: mockTowers.filter((t) => t.status === "decommissioned").length,
  }), []);

  const columns = [
    { key: "name", header: "Name", sortable: true },
    { key: "type", header: "Type", sortable: true, render: (_: unknown) => typeLabels[String(_)] ?? String(_) },
    { key: "region", header: "Region", sortable: true },
    { key: "height", header: "Height (m)", sortable: true },
    {
      key: "status", header: "Status", sortable: true,
      render: (_: unknown) => <StatusBadge status={String(_)} />,
    },
    {
      key: "healthScore", header: "Health Score", sortable: true,
      render: (_: unknown) => (
        <div className="flex items-center gap-2">
          <div className="h-2 w-16 overflow-hidden rounded-full bg-muted">
            <div
              className={`h-full rounded-full transition-all ${
                Number(_) >= 75 ? "bg-success" : Number(_) >= 50 ? "bg-warning" : "bg-destructive"
              }`}
              style={{ width: `${_}%` }}
            />
          </div>
          <span className={`text-xs font-medium ${
            Number(_) >= 75 ? "text-success" : Number(_) >= 50 ? "text-warning" : "text-destructive"
          }`}>{String(_)}%</span>
        </div>
      ),
    },
    { key: "lastInspection", header: "Last Inspection", sortable: true },
    {
      key: "actions", header: "Actions",
      render: (_: unknown, row: Record<string, unknown>) => (
        <Button
          variant="outline"
          size="sm"
          onClick={(e) => {
            e.stopPropagation();
            router.push(`/towers/${row.id}`);
          }}
        >
          View
        </Button>
      ),
    },
  ];

  return (
    <div className="page-container stagger-children">
      <PageHeader
        title="Fleet Overview"
        description={`${stats.total} total towers across ${regions.length} regions`}
        actions={
          <Button>
            <Plus className="mr-1.5 h-4 w-4" />
            Add Tower
          </Button>
        }
      />

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {[
          { label: "Total Towers", value: stats.total, icon: Building2, color: "text-primary" },
          { label: "Active", value: stats.active, icon: Activity, color: "text-success" },
          { label: "Under Maintenance", value: stats.maintenance, icon: Wrench, color: "text-warning" },
          { label: "Decommissioned", value: stats.decommissioned, icon: XCircle, color: "text-destructive" },
        ].map((stat, i) => (
          <Card key={i}>
            <CardContent className="flex items-center gap-3 p-4">
              <div className={`flex h-10 w-10 items-center justify-center rounded-lg bg-muted ${stat.color}`}>
                <stat.icon className="h-5 w-5" />
              </div>
              <div>
                <p className="text-2xl font-bold">{stat.value}</p>
                <p className="text-xs text-muted-foreground">{stat.label}</p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 sm:max-w-xs">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search towers..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9"
          />
        </div>
        <select
          value={regionFilter}
          onChange={(e) => setRegionFilter(e.target.value)}
          className="h-10 rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          <option value="all">All Regions</option>
          {regions.map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="h-10 rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          <option value="all">All Statuses</option>
          <option value="active">Active</option>
          <option value="under_maintenance">Under Maintenance</option>
          <option value="decommissioned">Decommissioned</option>
          <option value="inactive">Inactive</option>
        </select>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="h-10 rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          <option value="all">All Types</option>
          {types.map((t) => (
            <option key={t} value={t}>{typeLabels[t]}</option>
          ))}
        </select>
      </div>

      <div className="hidden lg:block">
        <DataTable
          columns={columns}
          data={filtered as unknown as Record<string, unknown>[]}
          pageSize={10}
          onRowClick={(row) => router.push(`/towers/${row.id}`)}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:hidden">
        {filtered.map((tower) => (
          <Card
            key={tower.id}
            className="cursor-pointer transition-colors hover:bg-muted/30"
            onClick={() => router.push(`/towers/${tower.id}`)}
          >
            <CardContent className="p-4">
              <div className="flex items-start justify-between">
                <div>
                  <p className="font-semibold">{tower.name}</p>
                  <p className="text-xs text-muted-foreground">{typeLabels[tower.type]} &middot; {tower.region}</p>
                </div>
                <StatusBadge status={tower.status} />
              </div>
              <div className="mt-3 flex items-center justify-between text-sm">
                <span className="text-muted-foreground">{tower.height}m</span>
                <div className="flex items-center gap-2">
                  <div className="h-2 w-16 overflow-hidden rounded-full bg-muted">
                    <div
                      className={`h-full rounded-full ${
                        tower.healthScore >= 75 ? "bg-success" : tower.healthScore >= 50 ? "bg-warning" : "bg-destructive"
                      }`}
                      style={{ width: `${tower.healthScore}%` }}
                    />
                  </div>
                  <span className={`text-xs font-medium ${
                    tower.healthScore >= 75 ? "text-success" : tower.healthScore >= 50 ? "text-warning" : "text-destructive"
                  }`}>{tower.healthScore}%</span>
                </div>
              </div>
              <p className="mt-1 text-xs text-muted-foreground">Last inspected: {tower.lastInspection}</p>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}

const types = ["monopole", "lattice", "guyed", "rooftop", "camouflaged"];
