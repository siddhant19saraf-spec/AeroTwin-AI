"use client";

import {
  Activity,
  ArrowRight,
  Bell,
  CloudSun,
  Cpu,
  FileBarChart,
  ListTodo,
  Navigation,
  Plane,
  Play,
  Radio,
  ScanEye,
  ShieldCheck,
  Wrench,
} from "lucide-react";
import { useMemo, useState } from "react";

import { KpiCard } from "@/components/charts/kpi-card";
import { AgentCard } from "@/components/shared/agent-card";
import { DataTable } from "@/components/shared/data-table";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import {
  useAgentEvents,
  useAgentRegistry,
  useTaskQueue,
  useWorkflows,
  type AgentRegistryEntry,
  type WorkflowExecution,
} from "@/hooks/use-agents";
import { cn } from "@/lib/utils";

const FALLBACK_AGENTS = [
  { name: "Weather Intelligence", status: "running" as const, icon: <CloudSun className="h-5 w-5" />, model: "gemini-flash-latest", tools: ["weather-api", "geo-spatial"], outputKey: "weather_report" },
  { name: "Mission Planner", status: "idle" as const, icon: <Navigation className="h-5 w-5" />, model: "gemini-flash-latest", tools: ["route-optimizer", "no-fly-zone"], outputKey: "mission_plan" },
  { name: "Drone Operations", status: "idle" as const, icon: <Plane className="h-5 w-5" />, model: "gemini-flash-latest", tools: ["drone-telemetry", "battery-monitor", "geofence"], outputKey: "drone_status" },
  { name: "Vision Inspector", status: "completed" as const, icon: <ScanEye className="h-5 w-5" />, model: "gemini-flash-latest", tools: ["image-analyzer", "defect-detector"], outputKey: "inspection_result" },
  { name: "Digital Twin", status: "running" as const, icon: <Cpu className="h-5 w-5" />, model: "gemini-flash-latest", tools: ["twin-sync", "state-manager"], outputKey: "twin_state" },
  { name: "Predictive Maintenance", status: "completed" as const, icon: <Wrench className="h-5 w-5" />, model: "gemini-flash-latest", tools: ["rul-calculator", "risk-scorer"], outputKey: "maintenance_predictions" },
  { name: "Safety Compliance", status: "idle" as const, icon: <ShieldCheck className="h-5 w-5" />, model: "gemini-flash-latest", tools: ["regulations-db", "audit-log"], outputKey: "safety_assessment" },
  { name: "Executive Reporting", status: "idle" as const, icon: <FileBarChart className="h-5 w-5" />, model: "gemini-flash-latest", tools: ["report-generator", "data-aggregator"], outputKey: "executive_report" },
  { name: "Notification Agent", status: "idle" as const, icon: <Bell className="h-5 w-5" />, model: "gemini-flash-latest", tools: ["send-notification", "approval-request"], outputKey: "notifications" },
];

const FALLBACK_PIPELINE = [
  { name: "Weather Intelligence", status: "completed", icon: CloudSun },
  { name: "Mission Planner", status: "running", icon: Navigation },
  { name: "Drone Operations", status: "completed", icon: Plane },
  { name: "Vision Inspector", status: "completed", icon: ScanEye },
  { name: "Digital Twin", status: "running", icon: Cpu },
  { name: "Predictive Maintenance", status: "completed", icon: Wrench },
  { name: "Safety Compliance", status: "idle", icon: ShieldCheck },
  { name: "Executive Reporting", status: "idle", icon: FileBarChart },
  { name: "Notification Agent", status: "idle", icon: Bell },
];

const FALLBACK_SESSIONS = [
  { id: "SES-001", message: "Multi-agent pipeline triggered by inspection T-042", status: "completed", timestamp: new Date(Date.now() - 60000).toISOString(), duration: "4m 12s" },
  { id: "SES-002", message: "Scheduled fleet-wide risk assessment", status: "completed", timestamp: new Date(Date.now() - 3600000).toISOString(), duration: "12m 45s" },
  { id: "SES-003", message: "Drone telemetry check for fleet drone-001", status: "running", timestamp: new Date(Date.now() - 7200000).toISOString(), duration: "8m 30s" },
  { id: "SES-004", message: "Weekly compliance audit pipeline execution", status: "completed", timestamp: new Date(Date.now() - 14400000).toISOString(), duration: "9m 20s" },
  { id: "SES-005", message: "Emergency defect analysis for Tower C19", status: "failed", timestamp: new Date(Date.now() - 28800000).toISOString(), duration: "2m 05s" },
  { id: "SES-006", message: "Predictive maintenance batch processing", status: "completed", timestamp: new Date(Date.now() - 86400000).toISOString(), duration: "22m 10s" },
  { id: "SES-007", message: "Critical alert notifications dispatched", status: "completed", timestamp: new Date(Date.now() - 172800000).toISOString(), duration: "5m 33s" },
  { id: "SES-008", message: "Executive report generation for Q2 2026", status: "completed", timestamp: new Date(Date.now() - 259200000).toISOString(), duration: "15m 00s" },
];

const FALLBACK_EVENTS = [
  { type: "workflow.started", source: "orchestrator", data: { workflow_id: "wf-demo-1" }, created_at: new Date(Date.now() - 90000).toISOString() },
  { type: "agent.completed", source: "vision_inspector", data: { workflow_id: "wf-demo-1" }, created_at: new Date(Date.now() - 60000).toISOString() },
  { type: "critical.finding", source: "vision_inspector", data: { severity: "critical" }, created_at: new Date(Date.now() - 30000).toISOString() },
  { type: "notification.sent", source: "notification_agent", data: { type: "defect_detected" }, created_at: new Date(Date.now() - 15000).toISOString() },
];

const AGENT_ICONS: Record<string, React.ReactNode> = {
  orchestrator: <Activity className="h-5 w-5" />,
  weather_intelligence: <CloudSun className="h-5 w-5" />,
  mission_planner: <Navigation className="h-5 w-5" />,
  drone_operations: <Plane className="h-5 w-5" />,
  vision_inspector: <ScanEye className="h-5 w-5" />,
  digital_twin: <Cpu className="h-5 w-5" />,
  predictive_maintenance: <Wrench className="h-5 w-5" />,
  safety_compliance: <ShieldCheck className="h-5 w-5" />,
  executive_reporting: <FileBarChart className="h-5 w-5" />,
  notification_agent: <Bell className="h-5 w-5" />,
};

const AGENT_ICON_COMPONENTS: Record<string, React.ComponentType<{ className?: string }>> = {
  orchestrator: Activity,
  weather_intelligence: CloudSun,
  mission_planner: Navigation,
  drone_operations: Plane,
  vision_inspector: ScanEye,
  digital_twin: Cpu,
  predictive_maintenance: Wrench,
  safety_compliance: ShieldCheck,
  executive_reporting: FileBarChart,
  notification_agent: Bell,
};

function healthToStatus(status: string): "idle" | "running" | "completed" | "error" {
  switch (status) {
    case "running": return "running";
    case "degraded": return "error";
    case "healthy": return "completed";
    default: return "idle";
  }
}

function workflowToSession(wf: WorkflowExecution) {
  const done = wf.steps.filter((s) => s.status === "completed").length;
  return {
    id: wf.id.slice(0, 8).toUpperCase(),
    message: `${wf.name} · ${done}/${wf.steps.length} steps`,
    status: wf.status,
    timestamp: wf.created_at,
    duration: wf.started_at && wf.completed_at
      ? `${Math.round((new Date(wf.completed_at).getTime() - new Date(wf.started_at).getTime()) / 1000)}s`
      : "—",
  };
}

export default function AiOperationsPage() {
  const [selectedSession, setSelectedSession] = useState<Record<string, unknown> | null>(null);

  const { data: registryData, isPending: registryPending } = useAgentRegistry();
  const { data: workflowsData, isPending: workflowsPending } = useWorkflows(undefined, true);
  const { data: queueData, isPending: queuePending } = useTaskQueue();
  const { data: eventsData, isPending: eventsPending } = useAgentEvents(20);

  const agents = useMemo(() => {
    if (registryPending) return FALLBACK_AGENTS;
    const entries = registryData?.agents ?? [];
    if (entries.length === 0) return FALLBACK_AGENTS;
    return entries
      .filter((a) => !a.is_root)
      .map((agent: AgentRegistryEntry) => ({
        name: agent.display_name,
        status: healthToStatus(agent.health?.status ?? "idle"),
        icon: AGENT_ICONS[agent.name] ?? <Activity className="h-5 w-5" />,
        model: agent.model,
        tools: agent.capabilities,
        outputKey: agent.output_key ?? undefined,
      }));
  }, [registryData, registryPending]);

  const pipeline = useMemo(() => {
    if (!registryData?.agents?.length) return FALLBACK_PIPELINE;
    return registryData.agents.filter((a) => !a.is_root).map((agent) => ({
      name: agent.display_name,
      status: healthToStatus(agent.health?.status ?? "idle"),
      icon: AGENT_ICON_COMPONENTS[agent.name] ?? Activity,
    }));
  }, [registryData]);

  const sessions = useMemo(() => {
    if (workflowsPending) return FALLBACK_SESSIONS;
    const wfs = workflowsData ?? [];
    if (wfs.length === 0) return FALLBACK_SESSIONS;
    return wfs.map(workflowToSession);
  }, [workflowsData, workflowsPending]);

  const events = useMemo(() => {
    if (eventsPending) return FALLBACK_EVENTS;
    const evts = eventsData ?? [];
    if (evts.length === 0) return FALLBACK_EVENTS;
    return evts;
  }, [eventsData, eventsPending]);

  const runningAgents = agents.filter((a) => a.status === "running").length;
  const failedCount = sessions.filter((s) => s.status === "failed").length;

  const sessionColumns = [
    { key: "id", header: "Session ID", sortable: true },
    {
      key: "message",
      header: "Message",
      sortable: true,
      render: (v: unknown) => <span className="max-w-xs truncate block">{String(v)}</span>,
    },
    {
      key: "status",
      header: "Status",
      sortable: true,
      render: (v: unknown) => <StatusBadge status={String(v)} />,
    },
    {
      key: "timestamp",
      header: "Timestamp",
      sortable: true,
      render: (v: unknown) => new Date(String(v)).toLocaleString(),
    },
    { key: "duration", header: "Duration", sortable: true },
  ];

  const eventColumns = [
    {
      key: "type",
      header: "Event Type",
      sortable: true,
      render: (v: unknown) => <code className="rounded bg-muted/50 px-1.5 py-0.5 font-mono text-[10px] text-primary">{String(v)}</code>,
    },
    { key: "source", header: "Source Agent", sortable: true },
    {
      key: "created_at",
      header: "Timestamp",
      sortable: true,
      render: (v: unknown) => new Date(String(v)).toLocaleString(),
    },
  ];

  return (
    <div className="page-container space-y-6 p-6">
      <PageHeader
        title="AI Operations Center"
        description="Multi-Agent System Monitor"
      />

      <div className="grid-kpi stagger-children">
        <KpiCard
          title="Registered Agents"
          value={agents.length}
          icon={<Activity className="h-5 w-5" />}
          description={registryData ? "Live from registry" : "Fallback data"}
        />
        <KpiCard
          title="Agents Running"
          value={runningAgents}
          icon={<Play className="h-5 w-5" />}
          description="Currently executing"
          variant="warning"
        />
        <KpiCard
          title="Queue Utilization"
          value={queuePending ? "—" : `${(queueData?.pending ?? 0) + (queueData?.running ?? 0)}`}
          icon={<ListTodo className="h-5 w-5" />}
          description={queuePending ? "Loading…" : `${queueData?.queued ?? 0} queued · ${queueData?.completed ?? 0} completed`}
        />
        <KpiCard
          title="Event Stream"
          value={events.length}
          icon={<Radio className="h-5 w-5" />}
          description={`${failedCount} failed workflows`}
          variant={failedCount > 0 ? "danger" : "success"}
        />
      </div>

      <section>
        <div className="section-header mb-4">
          <h2 className="section-title">Active Agents</h2>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-5">
          {agents.map((agent) => (
            <AgentCard key={agent.name} {...agent} />
          ))}
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-5">
        <section className="lg:col-span-3">
          <div className="section-header mb-4">
            <h2 className="section-title">Pipeline Execution Flow</h2>
          </div>
          <div className="glass-card p-4">
            <div className="flex items-center gap-2 overflow-x-auto pb-2">
              {pipeline.map((step, i) => (
                <div key={step.name} className="flex items-center gap-2 shrink-0">
                  <div className={cn(
                    "flex flex-col items-center gap-1 rounded-lg border p-3 min-w-[100px] transition-colors",
                    step.status === "running" && "border-primary bg-primary/5",
                    step.status === "completed" && "border-success bg-success/5",
                    step.status === "idle" && "border-muted bg-muted/10",
                    step.status === "error" && "border-destructive bg-destructive/5",
                  )}>
                    <step.icon className={cn(
                      "h-5 w-5",
                      step.status === "running" && "text-primary animate-pulse",
                      step.status === "completed" && "text-success",
                      step.status === "idle" && "text-muted-foreground",
                      step.status === "error" && "text-destructive",
                    )} />
                    <span className="text-[10px] font-medium text-center leading-tight">{step.name}</span>
                    <span className={cn(
                      "text-[8px] font-medium uppercase",
                      step.status === "running" && "text-primary",
                      step.status === "completed" && "text-success",
                      step.status === "idle" && "text-muted-foreground",
                      step.status === "error" && "text-destructive",
                    )}>
                      {step.status}
                    </span>
                  </div>
                  {i < pipeline.length - 1 && (
                    <ArrowRight className="h-4 w-4 shrink-0 text-muted-foreground" />
                  )}
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="lg:col-span-2">
          <div className="section-header mb-4">
            <h2 className="section-title">Recent Events</h2>
          </div>
          <div className="glass-card p-4">
            <DataTable
              columns={eventColumns}
              data={events as unknown as Record<string, unknown>[]}
              pageSize={5}
            />
          </div>
        </section>
      </div>

      <section>
        <div className="section-header mb-4">
          <h2 className="section-title">Session History</h2>
        </div>
        <DataTable
          columns={sessionColumns}
          data={sessions as unknown as Record<string, unknown>[]}
          pageSize={5}
          onRowClick={(row) => setSelectedSession(row)}
        />
      </section>

      {selectedSession && (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/40 sm:items-center" onClick={() => setSelectedSession(null)}>
          <div className="glass-card w-full max-w-lg rounded-t-xl p-6 sm:rounded-xl" onClick={(e) => e.stopPropagation()}>
            <h3 className="text-lg font-semibold mb-2">{String(selectedSession.id)}</h3>
            <p className="text-sm text-muted-foreground mb-4">{String(selectedSession.message)}</p>
            <div className="flex items-center gap-4 text-xs text-muted-foreground">
              <StatusBadge status={String(selectedSession.status)} />
              <span>Duration: {String(selectedSession.duration)}</span>
              <span>{new Date(String(selectedSession.timestamp)).toLocaleString()}</span>
            </div>
            <button className="mt-4 text-sm text-primary hover:underline" onClick={() => setSelectedSession(null)}>Close</button>
          </div>
        </div>
      )}
    </div>
  );
}
