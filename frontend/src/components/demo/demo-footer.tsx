"use client";

import { motion } from "framer-motion";
import { GitBranch, Lock, Mail, Rocket } from "lucide-react";
import Link from "next/link";

import { links } from "@/components/demo/demo-data";

const footerLinks = [
  {
    title: "Platform",
    items: [
      { label: "Live Demo", href: "#live-demo" },
      { label: "Mission Planner", href: "#mission-planner" },
      { label: "AI Agents", href: "#ai-agents" },
      { label: "Digital Twin", href: "#digital-twin" },
    ],
  },
  {
    title: "Resources",
    items: [
      { label: "GitHub", href: links.github },
      { label: "Documentation", href: links.docs },
      { label: "Presentation", href: links.presentation },
      { label: "Architecture", href: links.architecture },
    ],
  },
];

export function DemoFooter() {
  return (
    <footer className="mt-8 border-t border-border bg-card">
      <div className="mx-auto w-full max-w-7xl px-6 py-12">
        <div className="grid gap-10 md:grid-cols-4">
          <div className="md:col-span-2">
            <Link href="/demo" className="flex items-center gap-2.5">
              <div className="flex size-9 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-gemini text-white shadow-google">
                <Rocket className="size-[18px]" />
              </div>
              <div className="leading-tight">
                <p className="text-sm font-bold text-foreground">AeroTwin AI</p>
                <p className="text-[11px] font-medium text-muted-foreground">AI-Powered Drone Inspection</p>
              </div>
            </Link>
            <p className="mt-4 max-w-sm text-sm leading-relaxed text-muted-foreground">
              Autonomous drone inspection for telecom infrastructure — powered by Google ADK agents,
              Gemini vision, and realtime digital twins.
            </p>
            <div className="mt-5 flex items-center gap-3">
              <Link
                href={links.github}
                target="_blank"
                rel="noreferrer"
                className="flex size-10 items-center justify-center rounded-full border border-border bg-background text-muted-foreground transition-colors hover:border-primary/40 hover:text-primary"
                aria-label="GitHub"
              >
                <GitBranch className="size-[18px]" />
              </Link>
              <Link
                href="mailto:hello@aerotwin.ai"
                className="flex size-10 items-center justify-center rounded-full border border-border bg-background text-muted-foreground transition-colors hover:border-primary/40 hover:text-primary"
                aria-label="Email"
              >
                <Mail className="size-[18px]" />
              </Link>
              <span className="flex items-center gap-1.5 rounded-full bg-secondary px-3 py-1.5 text-xs font-medium text-muted-foreground">
                <Lock className="size-3.5 text-success" />
                JWT secured
              </span>
            </div>
          </div>

          {footerLinks.map((group) => (
            <div key={group.title}>
              <p className="mb-3 text-xs font-bold uppercase tracking-wider text-muted-foreground">
                {group.title}
              </p>
              <ul className="space-y-2">
                {group.items.map((item) => (
                  <li key={item.label}>
                    <Link
                      href={item.href}
                      target={item.href.startsWith("http") ? "_blank" : undefined}
                      rel={item.href.startsWith("http") ? "noreferrer" : undefined}
                      className="text-sm text-muted-foreground transition-colors hover:text-primary"
                    >
                      {item.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6, delay: 0.2 }}
          className="mt-10 flex flex-col items-center justify-between gap-3 border-t border-border pt-6 sm:flex-row"
        >
          <p className="text-xs text-muted-foreground">
            © 2026 AeroTwin AI · Google Builder Series Edition · Built with Next.js, Google ADK &amp; Gemini
          </p>
          <p className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
            <span className="relative flex size-2">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-success opacity-75" />
              <span className="relative inline-flex size-2 rounded-full bg-success" />
            </span>
            All systems operational
          </p>
        </motion.div>
      </div>
    </footer>
  );
}
