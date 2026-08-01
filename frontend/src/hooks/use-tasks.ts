"use client";

import { useQuery } from "@tanstack/react-query";

export interface AgentTask {
  id: string;
  agentName: string;
  task: string;
  status: "pending" | "running" | "completed" | "failed";
  startedAt: string;
  completedAt: string | null;
  duration: number | null;
  output: string;
}

const MOCK_AGENT_TASKS: AgentTask[] = [
  { id: "at1", agentName: "Weather Intelligence", task: "Fetch meteorological data for Tower A12 region", status: "completed", startedAt: new Date(Date.now() - 120000).toISOString(), completedAt: new Date(Date.now() - 75000).toISOString(), duration: 45, output: "Weather data retrieved: wind 12mph, visibility 8mi, no precipitation" },
  { id: "at2", agentName: "Mission Planner", task: "Generate optimal flight path for Tower B07 inspection", status: "idle" as unknown as "pending", startedAt: new Date(Date.now() - 60000).toISOString(), completedAt: null, duration: null, output: "Awaiting weather intelligence output..." },
  { id: "at3", agentName: "Vision Inspector", task: "Analyze 47 inspection images for structural defects", status: "completed", startedAt: new Date(Date.now() - 300000).toISOString(), completedAt: new Date(Date.now() - 10000).toISOString(), duration: 290, output: "12 defects found: 3 critical, 5 medium, 4 low severity" },
  { id: "at4", agentName: "Digital Twin", task: "Update twin state with latest inspection findings", status: "running", startedAt: new Date(Date.now() - 5000).toISOString(), completedAt: null, duration: null, output: "Synchronizing component scores for Tower A12..." },
  { id: "at5", agentName: "Predictive Maintenance", task: "Calculate RUL for all components across fleet", status: "completed", startedAt: new Date(Date.now() - 600000).toISOString(), completedAt: new Date(Date.now() - 120000).toISOString(), duration: 480, output: "RUL calculated for 156 components. 8 require attention within 30 days." },
  { id: "at6", agentName: "Safety Compliance", task: "Cross-reference defects against regulatory standards", status: "idle" as unknown as "pending", startedAt: new Date(Date.now() - 900000).toISOString(), completedAt: null, duration: null, output: "Waiting for Predictive Maintenance output..." },
  { id: "at7", agentName: "Executive Reporting", task: "Compile multi-agent summary for executive dashboard", status: "idle" as unknown as "pending", startedAt: new Date(Date.now() - 1800000).toISOString(), completedAt: null, duration: null, output: "Awaiting inputs from all upstream agents..." },
];

export function useAgentTasks() {
  return useQuery({
    queryKey: ["agent-tasks"],
    queryFn: async (): Promise<AgentTask[]> => {
      return MOCK_AGENT_TASKS;
    },
    staleTime: 30000,
  });
}
