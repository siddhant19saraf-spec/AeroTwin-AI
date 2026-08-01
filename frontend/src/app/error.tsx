"use client";

import { motion } from "framer-motion";
import { AlertTriangle, RefreshCw, RotateCcw } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { ErrorState } from "@/components/shared/error-state";
import { Button } from "@/components/ui/button";

export default function RootError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  const [showDetails, setShowDetails] = useState(false);
  const hasDigest = Boolean(error.digest);

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden bg-background px-6">
      <div className="pointer-events-none absolute inset-0" aria-hidden="true">
        <div className="absolute -top-40 left-1/2 h-[420px] w-[720px] -translate-x-1/2 rounded-full bg-destructive/10 blur-[120px]" />
        <div className="absolute bottom-0 right-10 h-64 w-64 rounded-full bg-warning/10 blur-[100px]" />
      </div>

      <motion.div
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
        className="relative w-full max-w-lg"
      >
        <ErrorState
          title="Something went wrong"
          description="A runtime error interrupted the application. Try again, and if the problem persists, use the diagnostics below or contact your administrator."
          error={error}
          onRetry={reset}
          showDiagnostics={false}
        />

        <div className="mt-4 flex flex-col items-center gap-4">
          <button
            type="button"
            onClick={() => setShowDetails((v) => !v)}
            className="flex items-center gap-1.5 text-xs font-medium text-muted-foreground transition-colors hover:text-foreground"
            aria-expanded={showDetails}
          >
            <AlertTriangle className="size-3.5" />
            {showDetails ? "Hide diagnostics" : "Show diagnostics"}
          </button>

          {showDetails && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              className="w-full overflow-hidden"
            >
              <div className="space-y-2 rounded-2xl border border-border bg-card p-4 shadow-sm">
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span className="font-semibold uppercase tracking-wider">Diagnostics</span>
                  {hasDigest && (
                    <span className="rounded-full bg-secondary px-2.5 py-0.5 font-mono">digest: {error.digest}</span>
                  )}
                </div>
                <pre className="overflow-x-auto whitespace-pre-wrap break-words rounded-xl bg-secondary p-3 text-xs leading-relaxed text-muted-foreground">
                  {error.message || "Unknown error"}
                </pre>
              </div>
            </motion.div>
          )}

          <div className="flex flex-wrap items-center justify-center gap-3">
            <Button onClick={reset} className="gap-2">
              <RotateCcw className="size-4" />
              Try again
            </Button>
            <Button variant="outline" asChild className="gap-2">
              <Link href="/dashboard">
                <RefreshCw className="size-4" />
                Go to Dashboard
              </Link>
            </Button>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
