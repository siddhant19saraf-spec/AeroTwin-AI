"use client";

import * as React from "react";

import { useDashboardStore } from "@/stores/dashboard-store";

const AGENT_STATUS_CYCLE = [
  { id: "weather", status: "completed" as const, progress: 100, task: "Weather analysis complete" },
  { id: "mission", status: "running" as const, progress: 72, task: "Computing optimal flight path" },
  { id: "vision", status: "running" as const, progress: 45, task: "YOLO inference on tower T-241" },
  { id: "twin", status: "idle" as const, progress: 0, task: "Awaiting inspection data" },
  { id: "predict", status: "idle" as const, progress: 0, task: "Awaiting twin update" },
  { id: "safety", status: "idle" as const, progress: 0, task: "Awaiting prediction data" },
  { id: "report", status: "idle" as const, progress: 0, task: "Awaiting all agents" },
  { id: "notif", status: "completed" as const, progress: 100, task: "All alerts delivered" },
];

const agentNames = ["Weather Intelligence", "Mission Planner", "Vision Inspector", "Digital Twin Agent", "Predictive Maintenance", "Safety Compliance", "Executive Reporting", "Notification Agent"];
const towerIds = ["T-241", "G-089", "M-034", "K-211", "S-056", "A-127", "P-312", "C-045", "R-118"];

const SAMPLE_MESSAGES = [
  "Drone R4-127 reached Tower T-241 — commencing inspection pass",
  "Structural analysis: 3 defects detected on Tower T-241",
  "Digital Twin sync: Tower G-089 updated to v1.43",
  "Fleet health scan: 342 towers checked — 2 anomalies found",
  "Weather advisory: Wind speeds increasing in Region 2",
  "Mission planner: Route optimized for Tower A-127 inspection",
  "Predictive model: Tower M-034 RUL recalculated — 18 days remaining",
  "Safety check: Tower G-089 structural load within limits",
  "Executive report: Daily fleet summary generated",
  "Anomaly detected: Temperature spike on Tower P-312",
  "Notification alert: Critical work order dispatched for Tower M-034",
  "Drone battery recharge complete — R4-127 ready for next mission",
  "Twin sync batch processing: 5 towers queued for update",
  "Weather radar: Storm cell approaching Region 3 — ETA 45 min",
  "Vision model retrained: +1.2% accuracy improvement on defect detection",
];

export function useDashboardRealtime() {
  const { tick, updateAgents, updateMetrics, addActivity } = useDashboardStore();
  const counterRef = React.useRef(0);

  React.useEffect(() => {
    const tickInterval = setInterval(() => tick(), 1000);
    const agentInterval = setInterval(() => updateAgents(), 8000);
    const metricsInterval = setInterval(() => updateMetrics(), 5000);
    const activityInterval = setInterval(() => {
      counterRef.current += 1;
      const agent = agentNames[Math.floor(Math.random() * agentNames.length)];
      const tower = towerIds[Math.floor(Math.random() * towerIds.length)];
      const useTower = Math.random() > 0.4;
      addActivity({
        id: `live-${Date.now()}`,
        timestamp: new Date().toLocaleTimeString("en-US", { hour12: false }),
        agent,
        message: SAMPLE_MESSAGES[Math.floor(Math.random() * SAMPLE_MESSAGES.length)],
        severity: (["info", "success", "warning", "error"] as const)[Math.floor(Math.random() * 3)],
        ...(useTower ? { tower } : {}),
      });
    }, 12000);
    const agentsInitInterval = setInterval(() => {
      useDashboardStore.setState((s) => ({
        agents: s.agents.map((a) => {
          const cycle = AGENT_STATUS_CYCLE.find((c) => c.id === a.id);
          return cycle ? { ...a, status: cycle.status, currentTask: cycle.task, progress: cycle.progress } : a;
        }),
      }));
    }, 30000);

    return () => {
      clearInterval(tickInterval);
      clearInterval(agentInterval);
      clearInterval(metricsInterval);
      clearInterval(activityInterval);
      clearInterval(agentsInitInterval);
    };
  }, [tick, updateAgents, updateMetrics, addActivity]);
}
