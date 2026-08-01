"use client";

import { motion } from "framer-motion";
import { Menu, Rocket, X } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { links } from "@/components/demo/demo-data";
import { Button } from "@/components/ui/button";

const navItems = [
  { label: "System Status", href: "#status" },
  { label: "Tour", href: "#tour" },
  { label: "Live Demo", href: "#live-demo" },
  { label: "Mission Planner", href: "#mission-planner" },
  { label: "AI Agents", href: "#ai-agents" },
  { label: "Telemetry", href: "#telemetry" },
  { label: "Digital Twin", href: "#digital-twin" },
  { label: "Maintenance", href: "#predictive" },
  { label: "Architecture", href: "#architecture" },
  { label: "Tech Stack", href: "#tech-stack" },
  { label: "Media", href: "#media" },
];

export function DemoNavbar() {
  const [open, setOpen] = useState(false);

  return (
    <motion.header
      initial={{ y: -24, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.4, ease: "easeOut" }}
      className="sticky top-0 z-40 border-b border-border/60 bg-background/80 backdrop-blur-md"
    >
      <div className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between px-6">
        <Link href="/demo" className="flex items-center gap-2.5">
          <div className="flex size-9 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-gemini text-white shadow-google">
            <Rocket className="size-[18px]" />
          </div>
          <div className="leading-tight">
            <p className="text-sm font-bold text-foreground">AeroTwin AI</p>
            <p className="text-[11px] font-medium text-muted-foreground">Demo Experience Center</p>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 xl:flex">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded-full px-3 py-1.5 text-sm font-medium text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground"
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-3 xl:flex">
          <Button variant="outline" size="sm" asChild>
            <Link href={links.github} target="_blank" rel="noreferrer">
              GitHub
            </Link>
          </Button>
          <Button size="sm" asChild>
            <Link href="/login">Back to Login</Link>
          </Button>
        </div>

        <button
          type="button"
          onClick={() => setOpen(!open)}
          className="flex size-10 items-center justify-center rounded-full text-muted-foreground hover:bg-secondary xl:hidden"
          aria-label="Toggle menu"
        >
          {open ? <X className="size-5" /> : <Menu className="size-5" />}
        </button>
      </div>

      {open && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          className="border-t border-border/60 bg-background/95 backdrop-blur-md xl:hidden"
        >
          <nav className="mx-auto grid w-full max-w-7xl grid-cols-2 gap-1 px-6 py-4">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className="rounded-xl px-3 py-2 text-sm font-medium text-muted-foreground hover:bg-secondary hover:text-foreground"
              >
                {item.label}
              </Link>
            ))}
          </nav>
          <div className="flex gap-3 px-6 pb-5">
            <Button variant="outline" size="sm" asChild className="flex-1">
              <Link href={links.github} target="_blank" rel="noreferrer">
                GitHub
              </Link>
            </Button>
            <Button size="sm" asChild className="flex-1">
              <Link href="/login">Back to Login</Link>
            </Button>
          </div>
        </motion.div>
      )}
    </motion.header>
  );
}
