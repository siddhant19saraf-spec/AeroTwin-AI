"use client";

import { motion } from "framer-motion";
import { Bot, Box, Brain, Camera, Route, Shield, Zap } from "lucide-react";

import { agents } from "@/components/demo/demo-data";
import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";

const iconMap: Record<string, typeof Bot> = {
  route: Route,
  camera: Camera,
  brain: Brain,
  box: Box,
  shield: Shield,
  fleet: Zap,
};

export function DemoAgents() {
  return (
    <DemoSection id="ai-agents">
      <DemoSectionHeader
        eyebrow="AI Agents"
        title="The Google ADK Agent Fleet"
        description="Seven specialized agents built with Google Agent Development Kit collaborate in real time to run every mission."
      />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {agents.map((agent, i) => {
          const Icon = iconMap[agent.icon] ?? Bot;
          return (
            <motion.div
              key={agent.name}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-40px" }}
              transition={{ duration: 0.4, delay: (i % 3) * 0.08 }}
              className="rounded-3xl border border-border bg-card p-6 shadow-sm transition-all hover:border-primary/40 hover:shadow-google"
            >
              <div className="flex items-center gap-3">
                <div className="flex size-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-primary to-gemini text-white shadow-sm">
                  <Icon className="size-5" />
                </div>
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-foreground">{agent.name}</p>
                  <p className="truncate text-xs text-muted-foreground">{agent.role}</p>
                </div>
                <span
                  className={`ml-auto flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold ${
                    agent.status === "active"
                      ? "bg-success/15 text-success"
                      : "bg-secondary text-muted-foreground"
                  }`}
                >
                  <span
                    className={`size-1.5 rounded-full ${
                      agent.status === "active" ? "animate-pulse bg-success" : "bg-muted-foreground/50"
                    }`}
                  />
                  {agent.status === "active" ? "Active" : "Idle"}
                </span>
              </div>

              <p className="mt-4 min-h-[2.5rem] text-sm leading-relaxed text-muted-foreground">
                {agent.task}
              </p>

              <div className="mt-4">
                <div className="flex items-center justify-between text-xs font-medium">
                  <span className="text-muted-foreground">Task progress</span>
                  <span className="text-foreground">{agent.progress}%</span>
                </div>
                <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-secondary">
                  <motion.div
                    initial={{ width: 0 }}
                    whileInView={{ width: `${agent.progress}%` }}
                    viewport={{ once: true }}
                    transition={{ duration: 1, ease: "easeOut", delay: 0.2 }}
                    className="h-full rounded-full bg-gradient-to-r from-primary to-gemini"
                  />
                </div>
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-border pt-3 text-xs font-medium">
                <span className="text-muted-foreground">Confidence</span>
                <span className="text-primary">{agent.confidence}%</span>
              </div>
            </motion.div>
          );
        })}
      </div>
    </DemoSection>
  );
}
