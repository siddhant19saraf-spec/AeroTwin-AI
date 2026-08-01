"use client";

import { motion } from "framer-motion";
import { Activity, Battery, Gauge, Wifi } from "lucide-react";

import { Sparkline } from "@/components/demo/demo-charts";
import { telemetryHistory } from "@/components/demo/demo-data";
import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";

const series = [
  { key: "altitude", label: "Altitude", unit: "m", color: "#4285F4", icon: Gauge, min: 70, max: 95 },
  { key: "battery", label: "Battery", unit: "%", color: "#34A853", icon: Battery, min: 70, max: 80 },
  { key: "speed", label: "Speed", unit: "m/s", color: "#8E24AA", icon: Activity, min: 9, max: 13 },
  { key: "signal", label: "Signal", unit: "dBm", color: "#FBBC05", icon: Wifi, min: -60, max: -48 },
] as const;

export function DemoTelemetry() {
  return (
    <DemoSection id="telemetry">
      <DemoSectionHeader
        eyebrow="Telemetry"
        title="Live Telemetry Dashboard"
        description="High-frequency sensor streams recorded over the last 15 minutes of flight."
      />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {series.map((s, i) => {
          const Icon = s.icon;
          const values = telemetryHistory.map((row) => row[s.key] as number);
          const latest = values[values.length - 1];
          return (
            <motion.div
              key={s.key}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-40px" }}
              transition={{ duration: 0.4, delay: i * 0.08 }}
              className="rounded-3xl border border-border bg-card p-6 shadow-sm transition-all hover:shadow-google"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
                  <Icon className="size-4" style={{ color: s.color }} />
                  {s.label}
                </div>
                <span className="text-sm font-bold tabular-nums" style={{ color: s.color }}>
                  {latest}
                  <span className="ml-1 text-[11px] font-medium text-muted-foreground">{s.unit}</span>
                </span>
              </div>
              <div className="mt-3">
                <Sparkline data={values} stroke={s.color} height={44} />
              </div>
              <div className="mt-2 flex justify-between text-[11px] font-medium text-muted-foreground">
                <span>09:40</span>
                <span>09:54</span>
              </div>
            </motion.div>
          );
        })}
      </div>
      <motion.div
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
        transition={{ delay: 0.3 }}
        className="mt-4 rounded-3xl border border-border bg-card p-5 shadow-sm"
      >
        <div className="mb-3 flex items-center justify-between">
          <p className="text-sm font-semibold text-foreground">Stream summary</p>
          <p className="text-xs text-muted-foreground">Updated 09:54 · 2s cadence</p>
        </div>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
          {[
            { k: "Packets", v: "4,212" },
            { k: "Drop rate", v: "0.02%" },
            { k: "Mean alt", v: "84.1 m" },
            { k: "Max speed", v: "12.8 m/s" },
            { k: "Link", v: "Stable" },
          ].map((s) => (
            <div key={s.k} className="rounded-2xl bg-secondary px-4 py-3">
              <p className="text-xs text-muted-foreground">{s.k}</p>
              <p className="mt-0.5 text-sm font-bold text-foreground">{s.v}</p>
            </div>
          ))}
        </div>
      </motion.div>
    </DemoSection>
  );
}
