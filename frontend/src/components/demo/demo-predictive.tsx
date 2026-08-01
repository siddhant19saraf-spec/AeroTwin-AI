"use client";

import { motion } from "framer-motion";
import { CalendarClock, Gauge, ShieldAlert, Sparkles } from "lucide-react";

import { predictiveData } from "@/components/demo/demo-data";
import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";

const riskColor = (risk: number) => {
  if (risk >= 80) return { bar: "bg-destructive", text: "text-destructive", badge: "bg-destructive/10 text-destructive" };
  if (risk >= 65) return { bar: "bg-warning", text: "text-warning", badge: "bg-warning/10 text-warning" };
  return { bar: "bg-success", text: "text-success", badge: "bg-success/10 text-success" };
};

export function DemoPredictive() {
  return (
    <DemoSection id="predictive">
      <DemoSectionHeader
        eyebrow="Predictive Maintenance"
        title="Forecast Before Failure"
        description="Machine-learning models predict component failure and remaining useful life across the tower fleet."
      />
      <div className="grid gap-4 lg:grid-cols-3">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.5 }}
          className="flex flex-col gap-4"
        >
          <div className="rounded-[2rem] border border-border bg-card p-6 shadow-sm">
            <p className="flex items-center gap-2 text-sm font-semibold text-foreground">
              <Gauge className="size-4 text-primary" />
              Fleet risk index
            </p>
            <p className="mt-3 text-4xl font-bold tracking-tight text-foreground">{predictiveData.risk}%</p>
            <div className="mt-4 h-2 overflow-hidden rounded-full bg-secondary">
              <motion.div
                initial={{ width: 0 }}
                whileInView={{ width: `${predictiveData.risk}%` }}
                viewport={{ once: true }}
                transition={{ duration: 1, ease: "easeOut" }}
                className="h-full rounded-full bg-gradient-to-r from-success via-warning to-destructive"
              />
            </div>
            <p className="mt-2 text-xs text-muted-foreground">
              Elevated · 12 towers above threshold
            </p>
          </div>

          <div className="rounded-[2rem] border border-border bg-card p-6 shadow-sm">
            <p className="flex items-center gap-2 text-sm font-semibold text-foreground">
              <ShieldAlert className="size-4 text-warning" />
              Avg. failure probability
            </p>
            <p className="mt-3 text-4xl font-bold tracking-tight text-warning">
              {predictiveData.failureProbability}%
            </p>
            <p className="mt-2 text-xs text-muted-foreground">Next 30 days · all components</p>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="rounded-[2rem] border border-border bg-card p-6 shadow-sm lg:col-span-2"
        >
          <div className="mb-5 flex items-center justify-between">
            <p className="text-sm font-semibold text-foreground">Component risk · Tower M-034</p>
            <span className="rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
              Model v3.2 · Gemini calibrated
            </span>
          </div>
          <div className="space-y-5">
            {predictiveData.components.map((c, i) => {
              const colors = riskColor(c.risk);
              return (
                <div key={c.name}>
                  <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-medium text-foreground">{c.name}</p>
                      <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${colors.badge}`}>
                        {c.risk}%
                      </span>
                    </div>
                    <div className="flex items-center gap-3 text-xs font-medium text-muted-foreground">
                      <span>RUL</span>
                      <span className="font-bold text-foreground">{c.rul}</span>
                    </div>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-secondary">
                    <motion.div
                      initial={{ width: 0 }}
                      whileInView={{ width: `${c.risk}%` }}
                      viewport={{ once: true }}
                      transition={{ duration: 1, ease: "easeOut", delay: 0.15 + i * 0.1 }}
                      className={`h-full rounded-full ${colors.bar}`}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          <div className="mt-6 flex items-start gap-3 rounded-2xl bg-gradient-to-br from-primary/10 to-gemini/10 p-5">
            <div className="mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
              <Sparkles className="size-[18px]" />
            </div>
            <div>
              <p className="text-sm font-semibold text-foreground">AI recommendation · {predictiveData.confidence}% confidence</p>
              <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
                {predictiveData.recommendation}
              </p>
            </div>
          </div>

          <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-secondary px-5 py-4">
            <div className="flex items-center gap-2 text-sm font-medium text-foreground">
              <CalendarClock className="size-4 text-primary" />
              Next maintenance window
            </div>
            <p className="text-sm font-bold text-foreground">
              Aug 14 · 08:00 <span className="ml-1 font-medium text-muted-foreground">(2 slots)</span>
            </p>
          </div>
        </motion.div>
      </div>
    </DemoSection>
  );
}
