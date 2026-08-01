"use client";

import { motion } from "framer-motion";
import { Box, Camera, Cloud, Code, Container, Database, Drone, Plane, Server, Sparkles, Target, Zap } from "lucide-react";

import { techStack } from "@/components/demo/demo-data";
import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";

const iconMap: Record<string, typeof Sparkles> = {
  spark: Sparkles,
  cloud: Cloud,
  server: Server,
  code: Code,
  database: Database,
  zap: Zap,
  container: Container,
  camera: Camera,
  target: Target,
  drone: Drone,
  plane: Plane,
  box: Box,
};

export function DemoStack() {
  return (
    <DemoSection id="tech-stack">
      <DemoSectionHeader
        eyebrow="Tech Stack"
        title="Powered by Google & Modern AI Infrastructure"
        description="Every layer of the platform is built with battle-tested, industry-leading technology."
      />
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
        {techStack.map((tech, i) => {
          const Icon = iconMap[tech.icon] ?? Sparkles;
          return (
            <motion.div
              key={tech.name}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-40px" }}
              transition={{ duration: 0.4, delay: (i % 4) * 0.06 }}
              className="flex items-center gap-3 rounded-3xl border border-border bg-card p-5 shadow-sm transition-all hover:border-primary/40 hover:shadow-google"
            >
              <div
                className="flex size-10 shrink-0 items-center justify-center rounded-xl text-white shadow-sm"
                style={{ backgroundColor: tech.color }}
              >
                <Icon className="size-5" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-foreground">{tech.name}</p>
                <p className="truncate text-xs text-muted-foreground">{tech.desc}</p>
              </div>
            </motion.div>
          );
        })}
      </div>
    </DemoSection>
  );
}
