"use client";

import { motion } from "framer-motion";
import { ArrowLeft, Compass, Home, Search, Satellite } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const quickLinks = [
  { label: "Dashboard", href: "/dashboard", icon: Home },
  { label: "Fleet Overview", href: "/predictions/fleet" },
  { label: "Digital Twin", href: "/digital-twin" },
  { label: "AI Operations", href: "/ai-operations" },
];

export default function NotFound() {
  const [query, setQuery] = useState("");
  const [searched, setSearched] = useState(false);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setSearched(true);
  };

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden bg-background px-6">
      <div className="pointer-events-none absolute inset-0" aria-hidden="true">
        <div className="absolute -top-40 left-1/2 h-[420px] w-[720px] -translate-x-1/2 rounded-full bg-primary/10 blur-[120px]" />
        <div className="absolute bottom-0 left-10 h-64 w-64 rounded-full bg-gemini/10 blur-[100px]" />
        <div className="absolute right-10 top-32 h-56 w-56 rounded-full bg-info/10 blur-[90px]" />
      </div>

      <motion.div
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
        className="relative flex flex-col items-center text-center"
      >
        <div className="relative mb-8">
          <motion.div
            animate={{ rotate: [0, -6, 0, 6, 0] }}
            transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
            className="flex size-28 items-center justify-center rounded-[2rem] bg-gradient-to-br from-primary via-gemini to-info shadow-google"
          >
            <Satellite className="size-12 text-white" />
          </motion.div>
          <div className="absolute -right-3 -top-3 flex size-11 items-center justify-center rounded-2xl bg-card shadow-google">
            <Search className="size-5 text-warning" />
          </div>
          <div className="absolute -bottom-3 -left-4 flex size-11 items-center justify-center rounded-2xl bg-card shadow-google">
            <Compass className="size-5 text-info" />
          </div>
        </div>

        <motion.p
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.15, duration: 0.5 }}
          className="text-sm font-bold uppercase tracking-[0.3em] text-primary"
        >
          Error 404
        </motion.p>
        <motion.h1
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.22, duration: 0.5 }}
          className="mt-3 text-4xl font-bold tracking-tight text-foreground md:text-5xl"
        >
          This route flew off course
        </motion.h1>
        <motion.p
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3, duration: 0.5 }}
          className="mt-4 max-w-md text-base leading-relaxed text-muted-foreground"
        >
          The page you are looking for doesn&apos;t exist or may have been moved to a new
          location. Try searching, or return to the mission control.
        </motion.p>

        <motion.form
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.38, duration: 0.5 }}
          onSubmit={handleSearch}
          className="relative mt-8 w-full max-w-md"
          role="search"
        >
          <Search className="absolute left-4 top-1/2 size-4.5 -translate-y-1/2 text-muted-foreground/60" />
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search drones, towers, missions, reports..."
            className="h-12 rounded-full pl-11 pr-28 shadow-google"
            aria-label="Search the platform"
          />
          <Button type="submit" size="sm" className="absolute right-1.5 top-1/2 h-9 -translate-y-1/2 rounded-full">
            Search
          </Button>
        </motion.form>

        {searched && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35 }}
            className="mt-3 w-full max-w-md rounded-2xl border border-border bg-card px-5 py-4 text-sm shadow-sm"
            role="status"
          >
            <p className="font-semibold text-foreground">No results for &quot;{query || "..."}&quot;</p>
            <p className="mt-0.5 text-muted-foreground">
              Try the quick links below, or head back to the dashboard.
            </p>
          </motion.div>
        )}

        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.46, duration: 0.5 }}
          className="mt-8 flex flex-wrap items-center justify-center gap-3"
        >
          <Button size="lg" asChild>
            <Link href="/dashboard">
              <Home className="mr-1.5 size-4" />
              Back to Dashboard
            </Link>
          </Button>
          <Button size="lg" variant="outline" asChild>
            <Link href="/demo">
              <ArrowLeft className="mr-1.5 size-4" />
              View Demo
            </Link>
          </Button>
        </motion.div>

        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.56, duration: 0.5 }}
          className="mt-10 flex flex-wrap items-center justify-center gap-2"
        >
          <span className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Quick access:
          </span>
          {quickLinks.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="rounded-full border border-border bg-card px-3.5 py-1.5 text-xs font-medium text-muted-foreground transition-all hover:border-primary/40 hover:text-primary"
            >
              {link.label}
            </Link>
          ))}
        </motion.div>
      </motion.div>
    </div>
  );
}
