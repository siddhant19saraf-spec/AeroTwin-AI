import { create } from "zustand";

import type { DashboardState, DashboardAgent, DashboardActivity, SystemMetrics, Insight, TowerNode, NotificationItem } from "@/types/dashboard";

const AGENTS: DashboardAgent[] = [
  { id: "weather", name: "Weather Intelligence", role: "Assessing conditions", status: "completed", currentTask: "Weather analysis complete", progress: 100, latency: 4.2, confidence: 98, executionTime: 4.2, model: "gemini-flash" },
  { id: "mission", name: "Mission Planner", role: "Planning inspection", status: "running", currentTask: "Computing optimal flight path", progress: 72, latency: 5.1, confidence: 95, executionTime: 3.7, model: "gemini-flash" },
  { id: "vision", name: "Vision Inspector", role: "Analyzing imagery", status: "running", currentTask: "YOLO inference on tower T-241", progress: 45, latency: 342, confidence: 87, executionTime: 18.5, model: "yolov8n" },
  { id: "twin", name: "Digital Twin Agent", role: "Syncing twin state", status: "idle", currentTask: "Awaiting inspection data", progress: 0, latency: 8.2, confidence: 96, executionTime: 0, model: "gemini-flash" },
  { id: "predict", name: "Predictive Maintenance", role: "Computing RUL", status: "idle", currentTask: "Awaiting twin update", progress: 0, latency: 6.8, confidence: 89, executionTime: 0, model: "gemini-flash" },
  { id: "safety", name: "Safety Compliance", role: "Checking compliance", status: "idle", currentTask: "Awaiting prediction data", progress: 0, latency: 5.5, confidence: 93, executionTime: 0, model: "gemini-flash" },
  { id: "report", name: "Executive Reporting", role: "Generating report", status: "idle", currentTask: "Awaiting all agents", progress: 0, latency: 8.0, confidence: 95, executionTime: 0, model: "gemini-flash" },
  { id: "notif", name: "Notification Agent", role: "Dispatching alerts", status: "completed", currentTask: "All alerts delivered", progress: 100, latency: 3.1, confidence: 99, executionTime: 1.2, model: "gemini-flash" },
];

const ACTIVITIES: DashboardActivity[] = [
  { id: "a1", timestamp: "09:32:15", agent: "Mission Planner", message: "Drone inspection mission launched for Tower T-241 (Region 4)", severity: "info", tower: "T-241" },
  { id: "a2", timestamp: "09:32:48", agent: "Vision Inspector", message: "Tower T-241 detected in frame — beginning structural analysis", severity: "info", tower: "T-241" },
  { id: "a3", timestamp: "09:33:12", agent: "Vision Inspector", message: "Rust detected on Tower T-241 structural joint — confidence 87.3%", severity: "warning", tower: "T-241" },
  { id: "a4", timestamp: "09:33:45", agent: "Digital Twin Agent", message: "Digital Twin for Tower T-241 updated to v1.42 — delta computed", severity: "success", tower: "T-241" },
  { id: "a5", timestamp: "09:34:02", agent: "Digital Twin Agent", message: "Health Score recalculated: 72.4 → 68.1 (corrosion penalty -4.3)", severity: "warning", tower: "T-241" },
  { id: "a6", timestamp: "09:34:28", agent: "Predictive Maintenance", message: "Failure prediction completed for Tower T-241 — RUL: 42 days", severity: "info", tower: "T-241" },
  { id: "a7", timestamp: "09:34:55", agent: "Predictive Maintenance", message: "Critical corrosion detected — structural integrity at risk within 21 days", severity: "error", tower: "T-241" },
  { id: "a8", timestamp: "09:35:20", agent: "Safety Compliance", message: "Safety assessment: Tower T-241 requires immediate maintenance", severity: "error", tower: "T-241" },
  { id: "a9", timestamp: "09:35:48", agent: "Executive Reporting", message: "Executive report generated — 3 action items identified", severity: "success" },
  { id: "a10", timestamp: "09:36:05", agent: "Mission Planner", message: "Next mission queued: Tower G-089 (Region 2) — high priority", severity: "info", tower: "G-089" },
  { id: "a11", timestamp: "09:36:30", agent: "Weather Intelligence", message: "Weather update: Winds 12km/h — conditions safe for flight", severity: "success" },
  { id: "a12", timestamp: "09:37:00", agent: "Vision Inspector", message: "Batch processing complete: 4/4 images analyzed, 7 defects found", severity: "info", tower: "T-241" },
  { id: "a13", timestamp: "09:37:22", agent: "Notification Agent", message: "Critical alert dispatched to maintenance team for Tower T-241", severity: "error", tower: "T-241" },
  { id: "a14", timestamp: "09:38:00", agent: "Digital Twin Agent", message: "Twin sync complete for Tower G-089 — structural delta +0.2%", severity: "success", tower: "G-089" },
  { id: "a15", timestamp: "09:38:30", agent: "Mission Planner", message: "Drone R4-127 battery at 65% — returning to base for recharge", severity: "warning" },
  { id: "a16", timestamp: "09:39:10", agent: "Vision Inspector", message: "Inspecting Tower M-034: crack detected on main support beam", severity: "error", tower: "M-034" },
  { id: "a17", timestamp: "09:39:45", agent: "Digital Twin Agent", message: "Twin M-034 updated: crack propagation model initialized", severity: "info", tower: "M-034" },
  { id: "a18", timestamp: "09:40:12", agent: "Predictive Maintenance", message: "RUL recalculated for Tower M-034: 14 days remaining", severity: "warning", tower: "M-034" },
  { id: "a19", timestamp: "09:40:48", agent: "Safety Compliance", message: "Tower M-034 flagged — immediate structural inspection ordered", severity: "error", tower: "M-034" },
  { id: "a20", timestamp: "09:41:20", agent: "Notification Agent", message: "High-priority work order created for Tower M-034 repair", severity: "error", tower: "M-034" },
  { id: "a21", timestamp: "09:42:00", agent: "Executive Reporting", message: "Daily fleet health summary distributed to operations team", severity: "success" },
  { id: "a22", timestamp: "09:42:35", agent: "Weather Intelligence", message: "Weather forecast updated: thunderstorms expected Region 3 at 14:00", severity: "warning" },
  { id: "a23", timestamp: "09:43:10", agent: "Mission Planner", message: "Mission R4-128 routed to avoid weather in Region 3", severity: "info" },
  { id: "a24", timestamp: "09:43:45", agent: "Vision Inspector", message: "Tower P-312 thermal scan complete — hotspot detected on transformer", severity: "warning", tower: "P-312" },
  { id: "a25", timestamp: "09:44:20", agent: "Digital Twin Agent", message: "Twin P-312 updated: electrical system model refreshed", severity: "info", tower: "P-312" },
  { id: "a26", timestamp: "09:45:00", agent: "Predictive Maintenance", message: "Transformer failure probability for Tower P-312: 72% within 30 days", severity: "error", tower: "P-312" },
];

const TOWERS: TowerNode[] = [
  { id: "T-241", name: "Tower T-241", lat: 40.7128, lng: -74.006, health: 68, risk: "high", status: "inspection", drone: true },
  { id: "G-089", name: "Tower G-089", lat: 40.7282, lng: -73.994, health: 82, risk: "medium", status: "active" },
  { id: "M-034", name: "Tower M-034", lat: 40.7580, lng: -73.9855, health: 45, risk: "critical", status: "maintenance" },
  { id: "K-211", name: "Tower K-211", lat: 40.7484, lng: -73.9857, health: 91, risk: "low", status: "active" },
  { id: "S-056", name: "Tower S-056", lat: 40.7061, lng: -74.0087, health: 76, risk: "medium", status: "active" },
  { id: "A-127", name: "Tower A-127", lat: 40.72, lng: -73.995, health: 88, risk: "low", status: "active" },
  { id: "P-312", name: "Tower P-312", lat: 40.735, lng: -73.99, health: 55, risk: "high", status: "active" },
  { id: "C-045", name: "Tower C-045", lat: 40.745, lng: -74.002, health: 93, risk: "low", status: "active" },
  { id: "R-118", name: "Tower R-118", lat: 40.715, lng: -73.98, health: 62, risk: "high", status: "inspection", drone: true },
];

interface DashboardStore extends DashboardState {
  updateAgents: () => void;
  addActivity: (activity: DashboardActivity) => void;
  updateMetrics: () => void;
  tick: () => void;
  markNotificationRead: (id: string) => void;
  clearNotifications: () => void;
}

function generateAgents(base: DashboardAgent[]): DashboardAgent[] {
  return base.map((a) => {
    if (a.status === "idle" && Math.random() > 0.85) {
      return { ...a, status: "running", progress: Math.floor(Math.random() * 40) + 10, executionTime: Math.floor(Math.random() * 15) + 5 };
    }
    if (a.status === "running") {
      const newProgress = Math.min(100, a.progress + Math.floor(Math.random() * 15) + 5);
      return { ...a, progress: newProgress, status: newProgress >= 100 ? "completed" : "running", executionTime: a.executionTime + Math.random() * 2 };
    }
    return a;
  });
}

function generateMetrics(): SystemMetrics {
  return {
    cpu: Math.floor(Math.random() * 30) + 25,
    gpu: Math.floor(Math.random() * 20) + 15,
    memory: Math.floor(Math.random() * 20) + 40,
    activeWorkflows: Math.floor(Math.random() * 3) + 2,
    queuedJobs: Math.floor(Math.random() * 5),
    completedJobs: 1247 + Math.floor(Math.random() * 3),
    failedJobs: Math.floor(Math.random() * 2),
    avgProcessingTime: Math.floor(Math.random() * 15) + 38,
    queueLength: Math.floor(Math.random() * 4),
  };
}

const INSIGHTS: Insight[] = [
  { id: "i1", type: "positive", message: "Fleet health improved by 3.2% over last week — maintenance schedule effective", metric: "Fleet Health", value: "+3.2%", trend: "up" },
  { id: "i2", type: "warning", message: "5 towers require inspection within 7 days to maintain compliance", metric: "Inspections Due", value: "5 towers", trend: "up" },
  { id: "i3", type: "negative", message: "Critical corrosion detected on Tower M-034 — structural integrity at risk", metric: "Risk Alert", value: "Critical", trend: "down" },
  { id: "i4", type: "info", message: "Predicted failure within 21 days for Tower T-241 — schedule intervention", metric: "RUL Alert", value: "21 days", trend: "down" },
  { id: "i5", type: "positive", message: "Maintenance cost reduced 12% this quarter through predictive scheduling", metric: "Cost Savings", value: "-12%", trend: "up" },
  { id: "i6", type: "info", message: "AI inspection accuracy reached 94.2% — 2.1% improvement over last month", metric: "AI Accuracy", value: "94.2%", trend: "up" },
  { id: "i7", type: "warning", message: "Severe weather advisory for Region 3 — drone missions may be grounded", metric: "Weather Risk", value: "High", trend: "up" },
  { id: "i8", type: "positive", message: "Predictive maintenance saved $24K this month — 8 critical failures avoided", metric: "Business Impact", value: "+$24K", trend: "up" },
];

const NOTIFICATIONS: NotificationItem[] = [
  { id: "n1", type: "critical", title: "Critical Defect Detected", message: "Crack discovered on Tower G-089 — immediate inspection required", timestamp: "09:34:55", read: false },
  { id: "n2", type: "warning", title: "Maintenance Overdue", message: "Tower M-034 maintenance overdue by 12 days", timestamp: "09:30:00", read: false },
  { id: "n3", type: "info", title: "Inspection Completed", message: "Tower T-241 inspection complete — report generated", timestamp: "09:35:48", read: false },
  { id: "n4", type: "success", title: "Mission Successful", message: "Drone mission R4-127 completed — all objectives met", timestamp: "09:29:15", read: true },
  { id: "n5", type: "warning", title: "Weather Advisory", message: "High winds forecast for Region 2 — missions may be delayed", timestamp: "09:15:00", read: true },
  { id: "n6", type: "info", title: "Digital Twin Updated", message: "Twin versions updated for 12 towers after inspection sync", timestamp: "09:38:12", read: false },
  { id: "n7", type: "success", title: "Routine Scan Complete", message: "Nightly fleet health scan completed — 342 towers OK", timestamp: "06:00:00", read: true },
  { id: "n8", type: "critical", title: "Transformer Hotspot", message: "Tower P-312 transformer temperature exceeds threshold", timestamp: "09:43:45", read: false },
];

export const useDashboardStore = create<DashboardStore>((set, get) => ({
  time: new Date().toLocaleTimeString("en-US", { hour12: false }),
  date: new Date().toLocaleDateString("en-US", { weekday: "long", year: "numeric", month: "long", day: "numeric" }),
  systemStatus: "operational",
  uptime: "14d 7h 32m",
  lastSync: "Just now",
  aiConfidence: 94.2,
  agents: AGENTS,
  activities: ACTIVITIES,
  metrics: generateMetrics(),
  fleet: { totalTowers: 342, healthyTowers: 287, atRiskTowers: 42, criticalTowers: 13, averageHealth: 87.3, activeMissions: 3, inspectedToday: 8, pendingInspections: 156 },
  insights: INSIGHTS,
  towers: TOWERS,
  notifications: NOTIFICATIONS,
  unreadNotifications: 5,
  missionStatus: "active",
  fleetStatus: "healthy",
  weatherSummary: { condition: "Partly Cloudy", temperature: 24, wind: 12, safe: true },
  buildVersion: "v2.4.1",
  deploymentEnv: "production",
  systemServices: {
    backend: { status: "operational", latency: 24, uptime: "14d 7h" },
    database: { status: "operational", latency: 8, uptime: "30d 2h" },
    redis: { status: "operational", latency: 2, uptime: "14d 7h" },
    websocket: { status: "operational", latency: 5, uptime: "14d 7h" },
    adk: { status: "operational", latency: 45, uptime: "7d 12h" },
    api: { status: "operational", latency: 12, uptime: "14d 7h" },
  },

  updateAgents: () => set({ agents: generateAgents(get().agents) }),

  addActivity: (activity) => set((s) => ({ activities: [activity, ...s.activities].slice(0, 100) })),

  updateMetrics: () => set({ metrics: generateMetrics() }),

  tick: () => {
    const now = new Date();
    set({
      time: now.toLocaleTimeString("en-US", { hour12: false }),
      date: now.toLocaleDateString("en-US", { weekday: "long", year: "numeric", month: "long", day: "numeric" }),
    });
  },

  markNotificationRead: (id) => set((s) => {
    const notifications = s.notifications.map((n) => (n.id === id ? { ...n, read: true } : n));
    return { notifications, unreadNotifications: notifications.filter((n) => !n.read).length };
  }),

  clearNotifications: () => set({ notifications: [], unreadNotifications: 0 }),
}));
