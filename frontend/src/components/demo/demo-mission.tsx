"use client";

import { motion } from "framer-motion";
import { CheckCircle2, Circle, Flag, PlayCircle, Rocket } from "lucide-react";

import { timelineEvents } from "@/components/demo/demo-data";
import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";

const statusIcon = {
  done: CheckCircle2,
  active: PlayCircle,
  pending: Circle,
};

const statusColor = {
  done: "text-success",
  active: "text-primary",
  pending: "text-border",
};

export function DemoMission() {
  return (
    <DemoSection id="mission-planner">
      <DemoSectionHeader
        eyebrow="Mission Planner"
        title="Mission Timeline · Tower A-127"
        description="Autonomous inspection mission orchestrated by the Mission Agent with full geofence safety."
      />
      <div className="grid gap-4 lg:grid-cols-3">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.5 }}
          className="rounded-[2rem] border border-border bg-card p-6 shadow-sm lg:col-span-2"
        >
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="flex items-center gap-2 text-base font-semibold text-foreground">
                <Rocket className="size-[18px] text-primary" />
                M-042 · Structural Inspection
              </p>
              <p className="mt-0.5 text-xs text-muted-foreground">Drone D-07 · Sector 12 · Planned 09:40</p>
            </div>
            <span className="flex items-center gap-1.5 rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
              <Flag className="size-3.5" />
              In Progress · 68%
            </span>
          </div>

          <ol className="relative space-y-0">
            {timelineEvents.map((event, i) => {
              const Icon = statusIcon[event.status as keyof typeof statusIcon];
              const color = statusColor[event.status as keyof typeof statusColor];
              return (
                <li key={event.time} className="relative flex gap-4 pb-6 last:pb-0">
                  {i < timelineEvents.length - 1 && (
                    <span className="absolute left-[13px] top-8 h-full w-px bg-border" />
                  )}
                  <Icon className={`relative z-10 mt-0.5 size-[26px] shrink-0 bg-card ${color}`} />
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-baseline gap-2">
                      <span className="text-xs font-semibold tabular-nums text-muted-foreground">
                        {event.time}
                      </span>
                      <span
                        className={`text-sm font-semibold ${
                          event.status === "pending" ? "text-muted-foreground" : "text-foreground"
                        }`}
                      >
                        {event.event}
                      </span>
                    </div>
                    <p className="mt-0.5 text-xs text-muted-foreground">{event.detail}</p>
                  </div>
                </li>
              );
            })}
          </ol>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="flex flex-col gap-4"
        >
          <div className="rounded-[2rem] border border-border bg-card p-6 shadow-sm">
            <p className="text-sm font-semibold text-foreground">Flight Parameters</p>
            <dl className="mt-4 space-y-3">
              {[
                { k: "Waypoints", v: "9" },
                { k: "Distance", v: "3.4 km" },
                { k: "Est. Duration", v: "32 min" },
                { k: "Max Altitude", v: "95 m" },
                { k: "Landing Pad", v: "L2 · Tower base" },
                { k: "Fallback", v: "Auto-RTL @ 40%" },
              ].map((row) => (
                <div key={row.k} className="flex items-center justify-between text-sm">
                  <dt className="text-muted-foreground">{row.k}</dt>
                  <dd className="font-semibold text-foreground">{row.v}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="rounded-[2rem] border border-success/30 bg-success/10 p-5 text-sm leading-relaxed text-success">
            <p className="font-semibold">Safety systems armed</p>
            <p className="mt-1 text-xs text-success/80">
              Geofence enforced · Obstacle avoidance on · Redundant link active · No-fly zones respected.
            </p>
          </div>
        </motion.div>
      </div>
    </DemoSection>
  );
}
