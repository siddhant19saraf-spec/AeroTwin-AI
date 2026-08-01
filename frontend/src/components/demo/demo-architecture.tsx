"use client";

import { motion } from "framer-motion";
import { Bot, ChartBar, Drone, Radio, Server } from "lucide-react";

import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";

const layers = [
  {
    label: "Edge Layer",
    items: ["Drone Fleet", "Telemetry Gateway"],
    accent: "#4285F4",
  },
  {
    label: "Core Layer",
    items: ["FastAPI Core", "Mission Planner", "Vision AI"],
    accent: "#8E24AA",
  },
  {
    label: "Intelligence Layer",
    items: ["Google ADK Agents", "Digital Twin Engine", "Predictive Models"],
    accent: "#34A853",
  },
  {
    label: "Experience Layer",
    items: ["Web Dashboard", "Live API", "Reports & Alerts"],
    accent: "#EA4335",
  },
];

const connections = [
  ["Drone Fleet", "Telemetry Gateway"],
  ["Telemetry Gateway", "FastAPI Core"],
  ["FastAPI Core", "Mission Planner"],
  ["FastAPI Core", "Vision AI"],
  ["FastAPI Core", "Google ADK Agents"],
  ["Vision AI", "Digital Twin Engine"],
  ["Google ADK Agents", "Digital Twin Engine"],
  ["Digital Twin Engine", "Predictive Models"],
  ["Digital Twin Engine", "Web Dashboard"],
];

export function DemoArchitecture() {
  return (
    <DemoSection id="architecture">
      <DemoSectionHeader
        eyebrow="Architecture"
        title="System Architecture"
        description="From drone edge hardware to the executive dashboard — everything connected through a realtime core."
      />
      <div className="grid gap-4 lg:grid-cols-4">
        {layers.map((layer, i) => (
          <motion.div
            key={layer.label}
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-40px" }}
            transition={{ duration: 0.4, delay: i * 0.08 }}
            className="rounded-[2rem] border border-border bg-card p-5 shadow-sm"
          >
            <p className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-muted-foreground">
              <span className="size-2 rounded-full" style={{ backgroundColor: layer.accent }} />
              {layer.label}
            </p>
            <ul className="space-y-2">
              {layer.items.map((item) => (
                <li
                  key={item}
                  className="rounded-xl bg-secondary px-3.5 py-2.5 text-sm font-medium text-foreground transition-colors hover:bg-primary/10"
                >
                  {item}
                </li>
              ))}
            </ul>
          </motion.div>
        ))}
      </div>

      <motion.div
        initial={{ opacity: 0, y: 16 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-40px" }}
        transition={{ duration: 0.5, delay: 0.2 }}
        className="mt-4 rounded-[2rem] border border-border bg-card p-6 shadow-sm"
      >
        <p className="mb-4 text-sm font-semibold text-foreground">Data flow · Live paths</p>
        <div className="grid gap-2.5 md:grid-cols-2 lg:grid-cols-3">
          {connections.map(([from, to], i) => (
            <div
              key={`${from}-${to}`}
              className="flex items-center gap-2 rounded-xl bg-secondary px-4 py-2.5 text-xs font-medium"
            >
              <span className="text-muted-foreground">{from}</span>
              <span className="relative flex h-px min-w-6 flex-1 bg-border">
                <span
                  className="absolute inset-y-0 left-0 w-1/3 animate-flow rounded-full"
                  style={{ animationDelay: `${i * 0.3}s` }}
                />
              </span>
              <span className="text-foreground">{to}</span>
            </div>
          ))}
        </div>
      </motion.div>

      <div className="mt-4 flex flex-wrap items-center justify-center gap-4 text-xs font-medium text-muted-foreground">
        <span className="flex items-center gap-1.5">
          <Drone className="size-3.5 text-primary" /> MAVLink over WebSocket
        </span>
        <span className="flex items-center gap-1.5">
          <Server className="size-3.5 text-gemini" /> REST · JWT · Event Bus
        </span>
        <span className="flex items-center gap-1.5">
          <Bot className="size-3.5 text-success" /> Google ADK · Gemini 2.5
        </span>
        <span className="flex items-center gap-1.5">
          <ChartBar className="size-3.5 text-info" /> Realtime dashboard
        </span>
        <span className="flex items-center gap-1.5">
          <Radio className="size-3.5 text-warning" /> 2s telemetry cadence
        </span>
      </div>
    </DemoSection>
  );
}
