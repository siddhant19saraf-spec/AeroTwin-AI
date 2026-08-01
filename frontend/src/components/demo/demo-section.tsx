"use client";

import { motion } from "framer-motion";
import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

interface DemoSectionProps {
  id?: string;
  children: ReactNode;
  className?: string;
}

export function DemoSection({ id, children, className }: DemoSectionProps) {
  return (
    <section id={id} className={cn("mx-auto w-full max-w-6xl scroll-mt-24 px-6 py-16 md:py-20", className)}>
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-80px" }}
        transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
      >
        {children}
      </motion.div>
    </section>
  );
}

interface DemoSectionHeaderProps {
  eyebrow: string;
  title: string;
  description?: string;
  center?: boolean;
}

export function DemoSectionHeader({ eyebrow, title, description, center = true }: DemoSectionHeaderProps) {
  return (
    <div className={cn("mb-12", center && "text-center")}>
      <span className="mb-3 inline-flex items-center gap-1.5 rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-primary">
        {eyebrow}
      </span>
      <h2 className="text-3xl font-bold tracking-tight text-foreground md:text-4xl">{title}</h2>
      {description && (
        <p className={cn("mt-3 max-w-2xl text-sm text-muted-foreground md:text-base", center && "mx-auto")}>
          {description}
        </p>
      )}
    </div>
  );
}

export function fadeUp() {
  return {
    hidden: { opacity: 0, y: 20 },
    visible: (i: number = 0) => ({
      opacity: 1,
      y: 0,
      transition: { duration: 0.5, delay: i * 0.08, ease: [0.22, 1, 0.36, 1] as const },
    }),
  };
}
