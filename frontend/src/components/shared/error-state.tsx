"use client";

import { AlertTriangle, Bug, ClipboardList, RefreshCw } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";

interface ErrorStateProps {
  title?: string;
  description?: string;
  error?: unknown;
  onRetry?: () => void;
  showDiagnostics?: boolean;
}

function getErrorMessage(error: unknown): string | null {
  if (!error) return null;
  if (error instanceof Error) return error.message;
  if (typeof error === "string") return error;
  try {
    return JSON.stringify(error);
  } catch {
    return null;
  }
}

export function ErrorState({
  title = "Something went wrong",
  description = "An unexpected error occurred. Try again, or check the diagnostic details below.",
  error,
  onRetry,
  showDiagnostics = true,
}: ErrorStateProps) {
  const [showDetails, setShowDetails] = useState(false);
  const message = getErrorMessage(error);

  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center gap-5 rounded-3xl border border-border bg-card px-6 py-16 text-center shadow-sm animate-fade-in"
    >
      <div className="relative">
        <div className="flex size-16 items-center justify-center rounded-full bg-destructive/10 animate-scale-in">
          <AlertTriangle className="size-7 text-destructive" />
        </div>
        <span className="absolute -right-1 -top-1 flex size-5 items-center justify-center rounded-full bg-warning/20">
          <Bug className="size-3 text-warning" />
        </span>
      </div>

      <div className="space-y-1.5">
        <h3 className="text-lg font-semibold text-foreground">{title}</h3>
        <p className="mx-auto max-w-md text-sm leading-relaxed text-muted-foreground">
          {description}
        </p>
      </div>

      {onRetry && (
        <Button onClick={onRetry} variant="default" className="gap-2">
          <RefreshCw className="size-4" />
          Try again
        </Button>
      )}

      {showDiagnostics && message && (
        <div className="w-full max-w-md">
          <button
            type="button"
            onClick={() => setShowDetails((v) => !v)}
            className="flex items-center gap-1.5 text-xs font-medium text-muted-foreground transition-colors hover:text-foreground"
            aria-expanded={showDetails}
          >
            <ClipboardList className="size-3.5" />
            {showDetails ? "Hide diagnostics" : "Show diagnostics"}
          </button>
          {showDetails && (
            <pre className="mt-2 overflow-x-auto rounded-xl bg-secondary p-3 text-left text-xs leading-relaxed text-muted-foreground">
              {message}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
