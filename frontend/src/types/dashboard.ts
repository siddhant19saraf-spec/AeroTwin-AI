export interface DashboardAgent {
  id: string;
  name: string;
  role: string;
  status: "idle" | "running" | "completed" | "error" | "thinking";
  currentTask: string;
  progress: number;
  latency: number;
  confidence: number;
  executionTime: number;
  model: string;
}

export interface DashboardActivity {
  id: string;
  timestamp: string;
  agent: string;
  message: string;
  severity: "info" | "success" | "warning" | "error";
  icon?: string;
  tower?: string;
  status?: string;
}

export interface SystemMetrics {
  cpu: number;
  gpu: number;
  memory: number;
  activeWorkflows: number;
  queuedJobs: number;
  completedJobs: number;
  failedJobs: number;
  avgProcessingTime: number;
  queueLength: number;
}

export interface FleetSummary {
  totalTowers: number;
  healthyTowers: number;
  atRiskTowers: number;
  criticalTowers: number;
  averageHealth: number;
  activeMissions: number;
  inspectedToday: number;
  pendingInspections: number;
}

export interface Insight {
  id: string;
  type: "positive" | "negative" | "info" | "warning";
  message: string;
  metric?: string;
  value?: string;
  trend?: "up" | "down" | "stable";
}

export interface TowerNode {
  id: string;
  name: string;
  lat: number;
  lng: number;
  health: number;
  risk: "low" | "medium" | "high" | "critical";
  status: "active" | "inspection" | "maintenance" | "offline";
  drone?: boolean;
}

export interface NotificationItem {
  id: string;
  type: "critical" | "warning" | "info" | "success";
  title: string;
  message: string;
  timestamp: string;
  read: boolean;
}

export interface SystemService {
  status: "operational" | "degraded" | "down";
  latency: number;
  uptime: string;
}

export interface DashboardState {
  time: string;
  date: string;
  systemStatus: "operational" | "degraded" | "maintenance";
  uptime: string;
  lastSync: string;
  aiConfidence: number;
  agents: DashboardAgent[];
  activities: DashboardActivity[];
  metrics: SystemMetrics;
  fleet: FleetSummary;
  insights: Insight[];
  towers: TowerNode[];
  notifications: NotificationItem[];
  unreadNotifications: number;
  missionStatus: "active" | "idle" | "completed";
  fleetStatus: "healthy" | "attention" | "critical";
  weatherSummary: { condition: string; temperature: number; wind: number; safe: boolean };
  buildVersion: string;
  deploymentEnv: string;
  systemServices: Record<string, SystemService>;
}
