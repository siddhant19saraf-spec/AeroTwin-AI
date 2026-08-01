"use client";

import { motion } from "framer-motion";
import { ArrowRight, Calendar, Check, FileText, GitBranch, Play } from "lucide-react";
import Image from "next/image";
import Link from "next/link";

import { links } from "@/components/demo/demo-data";
import { Button } from "@/components/ui/button";

const heroChecks = ["7 AI Agents", "Live Drone Control", "Digital Twin", "Predictive Maintenance"];

export function DemoHero() {
  return (
    <div className="relative overflow-hidden">
      <div className="pointer-events-none absolute inset-0 -z-10">
        <div className="absolute -top-32 left-1/2 h-[480px] w-[820px] -translate-x-1/2 rounded-full bg-primary/10 blur-[120px]" />
        <div className="absolute right-0 top-40 h-72 w-72 rounded-full bg-gemini/10 blur-[100px]" />
      </div>

      <div className="mx-auto grid w-full max-w-7xl items-center gap-12 px-6 pb-10 pt-16 md:pt-20 lg:grid-cols-2 lg:gap-8">
        <div>
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, ease: "easeOut" }}
            className="mb-5 inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/10 px-3.5 py-1.5 text-xs font-semibold text-primary"
          >
            <span className="relative flex size-2">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-success opacity-75" />
              <span className="relative inline-flex size-2 rounded-full bg-success" />
            </span>
            LIVE SYSTEM · Google Builder Series Edition
          </motion.div>

          <motion.h1
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.08, ease: "easeOut" }}
            className="text-4xl font-bold leading-[1.08] tracking-tight text-foreground md:text-[3.4rem]"
          >
            AeroTwin AI
            <span className="mt-2 block bg-gradient-to-r from-primary via-gemini to-info bg-clip-text text-transparent">
              Demo Experience Center
            </span>
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.16, ease: "easeOut" }}
            className="mt-5 max-w-xl text-base leading-relaxed text-muted-foreground md:text-lg"
          >
            Experience the complete AI-powered drone inspection platform — autonomous missions,
            Google ADK agent fleet, live digital twins, and predictive maintenance on telecom
            infrastructure.
          </motion.p>

          <motion.ul
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.24, ease: "easeOut" }}
            className="mt-6 flex flex-wrap gap-x-6 gap-y-2"
          >
            {heroChecks.map((check) => (
              <li key={check} className="flex items-center gap-2 text-sm font-medium text-foreground">
                <span className="flex size-5 items-center justify-center rounded-full bg-success/15">
                  <Check className="size-3 text-success" />
                </span>
                {check}
              </li>
            ))}
          </motion.ul>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.32, ease: "easeOut" }}
            className="mt-9 flex flex-wrap items-center gap-3"
          >
            <Button size="lg" asChild>
              <Link href="#live-demo">
                Start Live Demo
                <ArrowRight className="ml-1.5 size-4" />
              </Link>
            </Button>
            <Button size="lg" variant="outline" asChild>
              <Link href="#media">
                <Play className="mr-1.5 size-4 fill-current" />
                Watch Demo
              </Link>
            </Button>
            <Button size="lg" variant="ghost" asChild>
              <Link href={links.github} target="_blank" rel="noreferrer">
                <GitBranch className="mr-1.5 size-4" />
                Repository
              </Link>
            </Button>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.4, ease: "easeOut" }}
            className="mt-8 flex flex-wrap items-center gap-4 text-xs font-medium text-muted-foreground"
          >
            <span className="flex items-center gap-1.5">
              <Calendar className="size-3.5 text-primary" />
              Session · Live
            </span>
            <span className="flex items-center gap-1.5">
              <FileText className="size-3.5 text-primary" />
              Materials · Below
            </span>
          </motion.div>
        </div>

        <motion.div
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.7, delay: 0.2, ease: [0.22, 1, 0.36, 1] }}
          className="relative"
        >
          <div className="pointer-events-none absolute inset-6 -z-10 rounded-[2.5rem] bg-gradient-to-tr from-primary/15 via-gemini/10 to-info/15 blur-2xl" />
          <div className="overflow-hidden rounded-[2rem] border border-border bg-card shadow-google">
            <div className="flex items-center justify-between border-b border-border px-5 py-3">
              <div className="flex items-center gap-2">
                <span className="size-3 rounded-full bg-destructive/80" />
                <span className="size-3 rounded-full bg-warning/80" />
                <span className="size-3 rounded-full bg-success/80" />
              </div>
              <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                Mission Control · Live Feed
              </p>
            </div>
            <div className="relative">
              <Image
                src="/images/login-drone.png"
                alt="AeroTwin AI drone hovering over telecom tower"
                width={1536}
                height={1024}
                priority
                className="aspect-[3/2] w-full object-cover"
              />
              <div className="absolute inset-x-0 bottom-0 flex items-center justify-between bg-gradient-to-t from-black/60 to-transparent px-5 pb-4 pt-14">
                <div>
                  <p className="text-sm font-semibold text-white">D-07 · Tower A-127 Inspection</p>
                  <p className="text-xs text-white/70">Autonomous · Vision AI Engaged</p>
                </div>
                <span className="flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold text-white backdrop-blur-sm">
                  <span className="size-1.5 animate-pulse rounded-full bg-success" />
                  REC
                </span>
              </div>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
