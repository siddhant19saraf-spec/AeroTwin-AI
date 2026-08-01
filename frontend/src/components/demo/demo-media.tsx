"use client";

import { motion } from "framer-motion";
import { BookOpen, Clapperboard, Download, FileText, Folder, GitBranch, Play, Rocket } from "lucide-react";
import Image from "next/image";
import Link from "next/link";

import { links } from "@/components/demo/demo-data";
import { DemoSection, DemoSectionHeader } from "@/components/demo/demo-section";
import { Button } from "@/components/ui/button";

export function DemoMedia() {
  return (
    <DemoSection id="media">
      <DemoSectionHeader
        eyebrow="Media & Materials"
        title="Watch, Download, Explore"
        description="Everything you need to evaluate AeroTwin AI."
      />
      <div className="grid gap-4 lg:grid-cols-2">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.5 }}
          className="group relative overflow-hidden rounded-[2rem] border border-border bg-card shadow-sm"
        >
          <div className="relative">
            <Image
              src="/images/login-drone.png"
              alt="AeroTwin AI demo video preview"
              width={1536}
              height={1024}
              className="aspect-video w-full object-cover transition-transform duration-500 group-hover:scale-[1.02]"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-black/10 to-transparent" />
            <Link
              href="#live-demo"
              className="absolute left-1/2 top-1/2 flex size-16 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-white/95 text-primary shadow-google transition-transform hover:scale-105"
              aria-label="Jump to live demo"
            >
              <Play className="ml-0.5 size-7 fill-current" />
            </Link>
            <div className="absolute bottom-4 left-5 flex items-center gap-2">
              <Clapperboard className="size-4 text-white" />
              <p className="text-sm font-semibold text-white">Platform walkthrough · 4:32</p>
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="flex flex-col rounded-[2rem] border border-border bg-card p-8 shadow-sm"
        >
          <div className="flex items-center gap-3">
            <div className="flex size-12 items-center justify-center rounded-2xl bg-primary/10 text-primary">
              <Folder className="size-6" />
            </div>
            <div>
              <p className="text-lg font-bold text-foreground">Repository & Materials</p>
              <p className="text-sm text-muted-foreground">Full source code and presentation deck</p>
            </div>
          </div>

          <div className="mt-6 space-y-3">
            {[
              { icon: GitBranch, label: "GitHub Repository", sub: "aerotwin-ai/aerotwin-ai", href: links.github },
              { icon: BookOpen, label: "Documentation", sub: "docs.aerotwin.ai", href: links.docs },
              { icon: FileText, label: "Presentation Deck", sub: "AeroTwin-AI-Presentation.pdf", href: links.presentation },
              { icon: Rocket, label: "Architecture Spec", sub: "AeroTwin-AI-Architecture.pdf", href: links.architecture },
            ].map((item, i) => (
              <motion.div
                key={item.label}
                initial={{ opacity: 0, x: -12 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.35, delay: 0.2 + i * 0.07 }}
              >
                <Button variant="outline" className="w-full justify-between" asChild>
                  <Link href={item.href} target="_blank" rel="noreferrer">
                    <span className="flex items-center gap-3">
                      <item.icon className="size-4 text-primary" />
                      <span className="flex flex-col items-start leading-tight">
                        <span className="text-sm font-semibold">{item.label}</span>
                        <span className="text-[11px] font-medium text-muted-foreground">{item.sub}</span>
                      </span>
                    </span>
                    <Download className="size-4 text-muted-foreground" />
                  </Link>
                </Button>
              </motion.div>
            ))}
          </div>

          <div className="mt-auto pt-6">
            <Button className="w-full" size="lg" asChild>
              <Link href="/login">
                <Rocket className="mr-1.5 size-4" />
                Get Started — Back to Login
              </Link>
            </Button>
          </div>
        </motion.div>
      </div>
    </DemoSection>
  );
}
