"use client";

import { motion } from "framer-motion";
import { AlertTriangle, Box, RefreshCw, Wrench } from "lucide-react";

import { Sparkline } from "@/components/demo/demo-charts";
import { twinData } from "@/components/demo/demo-data";
import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";

const severityColor: Record<string, string> = {
  High: "text-destructive bg-destructive/10",
  Medium: "text-warning bg-warning/10",
  Low: "text-info bg-info/10",
};

export function DemoTwin() {
  return (
    <DemoSection id="digital-twin">
      <DemoSectionHeader
        eyebrow="Digital Twin"
        title="Live Digital Twin · Tower G-089"
        description="The physical tower's real-time digital replica, synced with sensor and inspection data."
      />
      <div className="grid gap-4 lg:grid-cols-5">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.5 }}
          className="overflow-hidden rounded-[2rem] border border-border bg-card shadow-sm lg:col-span-2"
        >
          <div className="flex items-center justify-between border-b border-border px-5 py-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
              <Box className="size-4 text-primary" />
              Tower G-089 · Twin 1:240
            </div>
            <span className="flex items-center gap-1 text-[11px] font-medium text-success">
              <RefreshCw className="size-3 animate-spin" style={{ animationDuration: "3s" }} />
              Synced &lt;1s
            </span>
          </div>
          <div className="flex items-center justify-center bg-[radial-gradient(circle_at_center,#EFF3F8_0%,#E7EDF5_60%,#DFE7F1_100%)] px-6 py-8">
            <svg viewBox="0 0 120 220" className="h-64 w-auto" aria-hidden="true">
              <defs>
                <linearGradient id="towersteel" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stopColor="#C6CDD6" />
                  <stop offset="50%" stopColor="#E8EBEF" />
                  <stop offset="100%" stopColor="#B8C0CA" />
                </linearGradient>
                <linearGradient id="antenna" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stopColor="#8E24AA" />
                  <stop offset="100%" stopColor="#4285F4" />
                </linearGradient>
              </defs>
              <motion.g
                initial={{ scaleY: 0, opacity: 0 }}
                whileInView={{ scaleY: 1, opacity: 1 }}
                viewport={{ once: true }}
                transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
                style={{ transformOrigin: "bottom" }}
              >
                <rect x="54" y="18" width="12" height="14" rx="2" fill="url(#antenna)" />
                <line x1="60" y1="18" x2="60" y2="6" stroke="#8E24AA" strokeWidth="1.5" />
                <circle cx="60" cy="5" r="2.5" fill="#EA4335" opacity={0.8}>
                  <animate attributeName="opacity" values="0.8;0.2;0.8" dur="1.6s" repeatCount="indefinite" />
                </circle>
                <line x1="60" y1="34" x2="60" y2="44" stroke="#9AA0A6" strokeWidth="2" />
                <line x1="47" y1="44" x2="73" y2="44" stroke="#9AA0A6" strokeWidth="3" />
                <polygon points="60,44 46,62 74,62" fill="url(#towersteel)" stroke="#ADB5C0" strokeWidth="1" />
                <polygon points="60,62 44,82 76,82" fill="url(#towersteel)" stroke="#ADB5C0" strokeWidth="1" />
                <polygon points="60,82 42,104 78,104" fill="url(#towersteel)" stroke="#ADB5C0" strokeWidth="1" />
                <polygon points="60,104 40,128 80,128" fill="url(#towersteel)" stroke="#ADB5C0" strokeWidth="1" />
                <polygon points="60,128 38,154 82,154" fill="url(#towersteel)" stroke="#ADB5C0" strokeWidth="1" />
                <polygon points="60,154 38,180 82,180" fill="url(#towersteel)" stroke="#ADB5C0" strokeWidth="1" />
                <line x1="44" y1="200" x2="76" y2="200" stroke="#ADB5C0" strokeWidth="3" />
                <circle cx="60" cy="205" r="6" fill="#4285F4" fillOpacity={0.15} stroke="#4285F4" strokeWidth="1.5" />
                <rect x="44" y="92" width="32" height="10" rx="2" fill="#EA4335" fillOpacity={0.25} stroke="#EA4335" strokeWidth="1" />
              </motion.g>
              <g>
                <text x="66" y="66" fontSize="5.5" fontWeight="700" fill="#EA4335">CRACK 3mm</text>
                <text x="66" y="97" fontSize="5.5" fontWeight="700" fill="#EA4335">CORROSION</text>
              </g>
            </svg>
          </div>
          <div className="border-t border-border px-5 py-3 text-[11px] font-medium text-muted-foreground">
            3D geometry · Mesh v4.2 · 12 sensors · 2 cameras
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="flex flex-col gap-4 lg:col-span-3"
        >
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-[2rem] border border-border bg-card p-6 shadow-sm">
              <div className="flex items-center justify-between">
                <p className="text-sm font-semibold text-foreground">Structural health</p>
                <span className="text-xs font-medium text-muted-foreground">Overall</span>
              </div>
              <div className="mt-4 flex items-end gap-2">
                <p className="text-4xl font-bold tracking-tight text-foreground">{twinData.health}%</p>
                <span className="mb-1.5 rounded-full bg-warning/15 px-2.5 py-0.5 text-xs font-semibold text-warning">
                  Monitor
                </span>
              </div>
              <div className="mt-4 h-2 overflow-hidden rounded-full bg-secondary">
                <motion.div
                  initial={{ width: 0 }}
                  whileInView={{ width: `${twinData.health}%` }}
                  viewport={{ once: true }}
                  transition={{ duration: 1.1, ease: "easeOut" }}
                  className="h-full rounded-full bg-gradient-to-r from-success via-warning to-destructive"
                />
              </div>
              <div className="mt-2 flex justify-between text-[11px] font-medium text-muted-foreground">
                <span>Healthy</span>
                <span>Critical</span>
              </div>
              <p className="mt-4 text-xs text-muted-foreground">
                Predicted health at next cycle:{" "}
                <span className="font-semibold text-foreground">{twinData.predicted}%</span>
              </p>
            </div>

            <div className="rounded-[2rem] border border-border bg-card p-6 shadow-sm">
              <p className="text-sm font-semibold text-foreground">Health trend · 20 cycles</p>
              <div className="mt-4">
                <Sparkline data={twinData.history} stroke="#4285F4" height={64} />
              </div>
              <p className="mt-3 text-xs text-muted-foreground">
                Delta last 30 days: <span className="font-semibold text-warning">−2.1%</span> · AI projection
                flagged
              </p>
            </div>
          </div>

          <div className="rounded-[2rem] border border-border bg-card p-6 shadow-sm">
            <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-foreground">
              <AlertTriangle className="size-4 text-warning" />
              Active findings on twin
            </div>
            <div className="space-y-2.5">
              {twinData.findings.map((f) => (
                <div
                  key={f.label}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-secondary px-4 py-3"
                >
                  <div className="flex items-center gap-2.5">
                    <Wrench className="size-4 text-muted-foreground" />
                    <p className="text-sm font-medium text-foreground">{f.label}</p>
                    <p className="text-xs text-muted-foreground">{f.detail}</p>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${severityColor[f.severity]}`}
                  >
                    {f.severity}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </motion.div>
      </div>
    </DemoSection>
  );
}
