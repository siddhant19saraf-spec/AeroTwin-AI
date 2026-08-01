"use client";

import { motion } from "framer-motion";
import { Battery, Compass, Gauge, MapPin, Navigation, Radio, Satellite, Signal } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";

const waypoints = [
  { x: 12, y: 78 },
  { x: 30, y: 62 },
  { x: 46, y: 70 },
  { x: 66, y: 34 },
  { x: 80, y: 44 },
  { x: 58, y: 18 },
];

interface Frame {
  battery: number;
  altitude: number;
  speed: number;
  heading: number;
  signal: number;
  latency: number;
  gps: string;
  t: string;
}

function telemetryFrame(prev: Frame, minute: number): Frame {
  return {
    battery: Math.max(40, prev.battery - 0.08),
    altitude: Math.round(80 + Math.sin(minute / 3) * 6 + (Math.random() - 0.5) * 1.5),
    speed: Number((10.5 + Math.sin(minute / 2.4) * 2 + (Math.random() - 0.5) * 0.8).toFixed(1)),
    heading: (prev.heading + Math.round((Math.random() - 0.5) * 8) + 360) % 360,
    signal: Math.round(-52 - Math.random() * 3),
    latency: Math.round(38 + Math.random() * 4),
    gps: `28.61${Math.floor(300 + Math.random() * 99)}° N, 77.20${Math.floor(800 + Math.random() * 99)}° E`,
    t: `${String(minute).padStart(2, "0")}:00`,
  };
}

const gauges = [
  { key: "altitude", label: "Altitude", unit: "m", icon: Satellite, color: "#4285F4", max: 120, invert: false },
  { key: "speed", label: "Speed", unit: "m/s", icon: Gauge, color: "#34A853", max: 20, invert: false },
  { key: "signal", label: "Signal", unit: "dBm", icon: Signal, color: "#FBBC05", max: -40, invert: true },
  { key: "latency", label: "Latency", unit: "ms", icon: Radio, color: "#8E24AA", max: 60, invert: true },
] as const;

export function DemoDrone() {
  const [frame, setFrame] = useState<Frame>(() => telemetryFrame(
    { battery: 76, altitude: 84, speed: 11.4, heading: 274, signal: -52, latency: 38, gps: "28.6139° N, 77.2090° E", t: "10:00" },
    0,
  ));
  const minuteRef = useRef(1);
  const [pathIndex, setPathIndex] = useState(0);

  useEffect(() => {
    const id = setInterval(() => {
      setFrame((prev) => telemetryFrame(prev, minuteRef.current++));
    }, 1800);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    const id = setInterval(() => {
      setPathIndex((i) => (i + 1) % waypoints.length);
    }, 2600);
    return () => clearInterval(id);
  }, []);

  const batteryPct = Math.max(0, Math.min(100, frame.battery));
  const drone = waypoints[pathIndex];

  return (
    <DemoSection id="live-demo">
      <DemoSectionHeader
        eyebrow="Live Demo"
        title="Live Drone Flight Simulation"
        description="Real-time telemetry streaming from drone D-07 as it inspects Tower A-127."
      />
      <div className="grid gap-4 lg:grid-cols-5">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.5 }}
          className="overflow-hidden rounded-[2rem] border border-border bg-card shadow-sm lg:col-span-3"
        >
          <div className="flex items-center justify-between border-b border-border px-5 py-3">
            <div className="flex items-center gap-2">
              <span className="relative flex size-2">
                <span className="absolute inline-flex size-full animate-ping rounded-full bg-success opacity-75" />
                <span className="relative inline-flex size-2 rounded-full bg-success" />
              </span>
              <p className="text-sm font-semibold text-foreground">Live Map · Sector 12</p>
            </div>
            <p className="text-xs font-medium text-muted-foreground">{frame.gps}</p>
          </div>
          <div className="relative h-[380px] bg-[radial-gradient(circle_at_center,#EFF3F8_0%,#E7EDF5_55%,#DFE7F1_100%)] p-4">
            <svg viewBox="0 0 100 100" className="size-full" preserveAspectRatio="none">
              <defs>
                <linearGradient id="flightline" x1="0" y1="1" x2="1" y2="0">
                  <stop offset="0%" stopColor="#4285F4" stopOpacity="0.15" />
                  <stop offset="100%" stopColor="#4285F4" />
                </linearGradient>
              </defs>
              {waypoints.slice(0, pathIndex + 1).map((w, i) => (
                <line
                  key={i}
                  x1={waypoints[i].x}
                  y1={waypoints[i].y}
                  x2={waypoints[i + 1] ? waypoints[i + 1].x : w.x}
                  y2={waypoints[i + 1] ? waypoints[i + 1].y : w.y}
                  stroke={i < pathIndex ? "#4285F4" : "#4285F4"}
                  strokeOpacity={i < pathIndex ? 0.9 : 0.3}
                  strokeWidth={1}
                  strokeDasharray="3 2"
                />
              ))}
              {waypoints.map((w, i) => (
                <g key={i}>
                  <circle cx={w.x} cy={w.y} r={1.6} fill="#FFFFFF" stroke="#4285F4" strokeWidth={0.7} />
                  {i === 0 && (
                    <text x={w.x} y={w.y - 2.4} fontSize={2.6} fill="#5F6368" fontWeight={700}>
                      Takeoff
                    </text>
                  )}
                </g>
              ))}
              <circle cx={waypoints[5].x} cy={waypoints[5].y} r={2.4} fill="#34A853" fillOpacity={0.2}>
                <animate attributeName="r" values="2.4;3.6;2.4" dur="2s" repeatCount="indefinite" />
              </circle>
              <motion.g
                key={pathIndex}
                initial={{ opacity: 0, scale: 0.6 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.3 }}
                style={{ transform: `translate(${drone.x}px, ${drone.y}px)` }}
              >
                <circle r={2} fill="#EA4335" stroke="#FFFFFF" strokeWidth={0.6} />
                <circle r={1} fill="#EA4335" opacity={0.4}>
                  <animate attributeName="r" values="1;2.6;1" dur="1.4s" repeatCount="indefinite" />
                  <animate attributeName="opacity" values="0.4;0;0.4" dur="1.4s" repeatCount="indefinite" />
                </circle>
              </motion.g>
            </svg>
            <div className="absolute left-4 top-4 rounded-xl border border-border/70 bg-white/85 px-3 py-2 text-[11px] font-medium text-muted-foreground backdrop-blur-sm">
              {waypoints.length} waypoints · Geofence active
            </div>
            <div className="absolute bottom-4 left-4 rounded-xl border border-border/70 bg-white/85 px-3 py-2 text-[11px] font-medium text-muted-foreground backdrop-blur-sm">
              Next: Tower Base · Landing Pad L2
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="flex flex-col gap-4 lg:col-span-2"
        >
          <div className="rounded-[2rem] border border-border bg-card p-6 shadow-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="flex size-10 items-center justify-center rounded-2xl bg-primary/10 text-primary">
                  <Navigation className="size-5" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-foreground">Drone D-07</p>
                  <p className="text-xs text-muted-foreground">Mission in progress · 68%</p>
                </div>
              </div>
              <span className="flex items-center gap-1.5 rounded-full bg-success/15 px-3 py-1 text-xs font-semibold text-success">
                <span className="size-1.5 animate-pulse rounded-full bg-success" />
                FLYING
              </span>
            </div>

            <div className="mt-5 grid grid-cols-2 gap-3">
              <div className="rounded-2xl bg-secondary p-4">
                <p className="text-xs font-medium text-muted-foreground">Battery</p>
                <p className="mt-1 text-2xl font-bold text-foreground">{batteryPct.toFixed(0)}%</p>
                <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-border">
                  <div
                    className="h-full rounded-full bg-success transition-all duration-700"
                    style={{ width: `${batteryPct}%` }}
                  />
                </div>
              </div>
              <div className="rounded-2xl bg-secondary p-4">
                <p className="text-xs font-medium text-muted-foreground">Heading</p>
                <div className="mt-1 flex items-center gap-2">
                  <Compass className="size-5 text-primary" />
                  <p className="text-2xl font-bold text-foreground">{frame.heading}°</p>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">NE · stabilized</p>
              </div>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-3">
              {gauges.map((g) => {
                const raw = frame[g.key];
                const val = g.invert ? Math.abs(raw as number) : (raw as number);
                const max = g.max as number;
                const pct = Math.max(0, Math.min(100, (val / max) * 100));
                const Icon = g.icon;
                return (
                  <div key={g.key} className="rounded-2xl bg-secondary p-4">
                    <div className="flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
                      <Icon className="size-3.5" style={{ color: g.color }} />
                      {g.label}
                    </div>
                    <p className="mt-1 text-2xl font-bold text-foreground">
                      {raw}
                      <span className="ml-1 text-xs font-medium text-muted-foreground">{g.unit}</span>
                    </p>
                    <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-border">
                      <div
                        className="h-full rounded-full transition-all duration-700"
                        style={{ width: `${pct}%`, backgroundColor: g.color }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="flex items-center gap-3 rounded-[2rem] border border-border bg-card px-5 py-4 shadow-sm">
            <div className="flex size-10 shrink-0 items-center justify-center rounded-2xl bg-warning/15 text-warning">
              <Battery className="size-5" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-foreground">
                Auto-RTL armed at 40% battery
              </p>
              <p className="text-xs text-muted-foreground">Estimated return: 7 min · {frame.t}</p>
            </div>
            <MapPin className="size-4 shrink-0 text-muted-foreground" />
          </div>
        </motion.div>
      </div>
    </DemoSection>
  );
}
