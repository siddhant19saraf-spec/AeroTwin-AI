"use client";

import { motion, useInView } from "framer-motion";
import { Activity } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { systemStats } from "@/components/demo/demo-data";
import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";

function CountUp({
  value,
  suffix = "",
  decimals = 0,
  duration = 1.6,
}: {
  value: number;
  suffix?: string;
  decimals?: number;
  duration?: number;
}) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true, margin: "-40px" });
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    if (!inView) return;
    let raf: number;
    const start = performance.now();
    const tick = (now: number) => {
      const t = Math.min((now - start) / (duration * 1000), 1);
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(value * eased);
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [inView, value, duration]);

  return (
    <span ref={ref}>
      {display.toFixed(decimals)}
      {suffix}
    </span>
  );
}

export function DemoStatus() {
  return (
    <DemoSection id="status">
      <DemoSectionHeader
        eyebrow="System Status"
        title="Fleet Operations · Live"
        description="Real-time operational status of the AeroTwin AI platform across the fleet."
      />
      <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
        {systemStats.map((stat, i) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-40px" }}
            transition={{ duration: 0.4, delay: i * 0.07 }}
            className="rounded-3xl border border-border bg-card p-6 text-center shadow-sm transition-shadow hover:shadow-google"
          >
            <p className="text-3xl font-bold tracking-tight text-primary md:text-4xl">
              <CountUp value={stat.value} suffix={stat.suffix} decimals={stat.decimals ?? 0} />
            </p>
            <p className="mt-1.5 text-sm font-medium text-muted-foreground">{stat.label}</p>
          </motion.div>
        ))}
      </div>
      <motion.div
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
        transition={{ delay: 0.4, duration: 0.5 }}
        className="mt-6 flex items-center justify-center gap-2 rounded-full border border-success/25 bg-success/10 px-4 py-2 text-sm font-semibold text-success"
      >
        <Activity className="size-4" />
        All systems operational · Mission Planner connected · 99.98% uptime
      </motion.div>
    </DemoSection>
  );
}
