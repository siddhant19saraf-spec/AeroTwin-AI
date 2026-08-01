"use client";

import { AnimatePresence, motion } from "framer-motion";
import {
  Box,
  Camera,
  ChartBar,
  Drone,
  Monitor,
  MousePointerClick,
  Route,
  Truck,
  Wrench,
  X,
} from "lucide-react";
import { useState } from "react";

import { tourFeatures } from "@/components/demo/demo-data";
import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";

const iconMap: Record<string, typeof Drone> = {
  drone: Drone,
  route: Route,
  camera: Camera,
  box: Box,
  wrench: Wrench,
  fleet: Truck,
  monitor: Monitor,
  chart: ChartBar,
};

export function DemoTour() {
  const [active, setActive] = useState<number | null>(null);

  const selected = active !== null ? tourFeatures[active] : null;

  return (
    <DemoSection id="tour">
      <DemoSectionHeader
        eyebrow="Platform Tour"
        title="Explore the Platform"
        description="Click any module to take a closer look at what powers AeroTwin AI."
      />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {tourFeatures.map((feature, i) => {
          const Icon = iconMap[feature.icon] ?? Box;
          return (
            <motion.button
              key={feature.title}
              type="button"
              onClick={() => setActive(i)}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-40px" }}
              transition={{ duration: 0.4, delay: (i % 4) * 0.06 }}
              whileHover={{ y: -4 }}
              className="group flex flex-col rounded-3xl border border-border bg-card p-6 text-left shadow-sm transition-colors hover:border-primary/40 hover:shadow-google"
            >
              <div className="mb-4 flex size-11 items-center justify-center rounded-2xl bg-primary/10 text-primary transition-colors group-hover:bg-primary group-hover:text-white">
                <Icon className="size-5" />
              </div>
              <h3 className="text-base font-semibold text-foreground">{feature.title}</h3>
              <p className="mt-1.5 flex-1 text-sm leading-relaxed text-muted-foreground">
                {feature.description}
              </p>
              <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-primary">
                <MousePointerClick className="size-3.5" />
                Take a tour
              </span>
            </motion.button>
          );
        })}
      </div>

      <AnimatePresence>
        {selected && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm"
            onClick={() => setActive(null)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 16 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 16 }}
              transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
              onClick={(e) => e.stopPropagation()}
              className="w-full max-w-lg overflow-hidden rounded-[2rem] border border-border bg-card shadow-2xl"
            >
              <div className="relative bg-gradient-to-br from-primary via-gemini to-info p-8 pb-6">
                <button
                  type="button"
                  onClick={() => setActive(null)}
                  className="absolute right-4 top-4 flex size-9 items-center justify-center rounded-full bg-white/20 text-white backdrop-blur-sm transition-colors hover:bg-white/30"
                  aria-label="Close"
                >
                  <X className="size-[18px]" />
                </button>
                <div className="mb-3 flex size-12 items-center justify-center rounded-2xl bg-white/20 text-white backdrop-blur-sm">
                  {(() => {
                    const Icon = iconMap[selected.icon] ?? Box;
                    return <Icon className="size-6" />;
                  })()}
                </div>
                <h3 className="text-2xl font-bold text-white">{selected.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-white/80">{selected.description}</p>
              </div>
              <div className="grid gap-6 p-8">
                <div>
                  <p className="mb-3 text-xs font-bold uppercase tracking-wider text-muted-foreground">
                    Highlights
                  </p>
                  <ul className="space-y-2">
                    {selected.highlights.map((h) => (
                      <li
                        key={h}
                        className="flex items-center gap-2.5 rounded-xl bg-secondary px-4 py-2.5 text-sm font-medium text-foreground"
                      >
                        <span className="size-1.5 shrink-0 rounded-full bg-primary" />
                        {h}
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  {selected.stats.map((s) => (
                    <div
                      key={s.label}
                      className="rounded-2xl border border-border bg-card p-4 text-center"
                    >
                      <p className="text-xl font-bold text-primary">{s.value}</p>
                      <p className="mt-0.5 text-xs font-medium text-muted-foreground">{s.label}</p>
                    </div>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => setActive(null)}
                  className="w-full rounded-full bg-primary py-3 text-sm font-semibold text-white shadow-google transition-all hover:bg-primary/90 active:scale-[0.99]"
                >
                  Continue Exploring
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </DemoSection>
  );
}
