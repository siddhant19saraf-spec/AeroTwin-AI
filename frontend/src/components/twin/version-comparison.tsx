"use client";

import { GitCompare, ArrowRight, TrendingUp, TrendingDown, Minus } from "lucide-react";
import { useState } from "react";

import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/shared/card";
import { Button } from "@/components/ui/button";
import type { TwinDiffResponse } from "@/services/twin-service";

interface VersionCompareProps {
  versions: { version: number; health_score: number | null; created_at: string }[];
  onCompare: (fromVersion: number, toVersion: number) => Promise<TwinDiffResponse | null>;
}

export function VersionComparison({ versions, onCompare }: VersionCompareProps) {
  const [from, setFrom] = useState<number | null>(versions.length >= 2 ? versions[1]?.version ?? null : null);
  const [to, setTo] = useState<number | null>(versions.length >= 1 ? versions[0]?.version ?? null : null);
  const [result, setResult] = useState<TwinDiffResponse | null>(null);
  const [comparing, setComparing] = useState(false);

  const handleCompare = async () => {
    if (from === null || to === null) return;
    setComparing(true);
    try {
      const res = await onCompare(from, to);
      setResult(res);
    } finally {
      setComparing(false);
    }
  };

  const sorted = [...versions].sort((a, b) => b.version - a.version);

  const renderDelta = (value: unknown) => {
    if (typeof value !== "number") return <Minus className="h-4 w-4 text-muted-foreground" />;
    if (value > 0) return <TrendingUp className="h-4 w-4 text-success" />;
    if (value < 0) return <TrendingDown className="h-4 w-4 text-destructive" />;
    return <Minus className="h-4 w-4 text-muted-foreground" />;
  };

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm flex items-center gap-2">
          <GitCompare className="h-4 w-4" />
          Version Comparison
        </CardTitle>
        <CardDescription>Compare twin state between versions</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {sorted.length < 2 ? (
          <p className="text-sm text-muted-foreground">Need at least 2 versions to compare</p>
        ) : (
          <>
            <div className="flex items-center gap-3">
              <select
                value={from ?? ""}
                onChange={(e) => setFrom(Number(e.target.value))}
                className="flex-1 h-9 rounded-md border border-input bg-background px-2 text-xs"
              >
                {sorted.map((v) => (
                  <option key={v.version} value={v.version}>
                    v{v.version} ({v.health_score ?? "N/A"})
                  </option>
                ))}
              </select>
              <ArrowRight className="h-4 w-4 shrink-0 text-muted-foreground" />
              <select
                value={to ?? ""}
                onChange={(e) => setTo(Number(e.target.value))}
                className="flex-1 h-9 rounded-md border border-input bg-background px-2 text-xs"
              >
                {sorted.map((v) => (
                  <option key={v.version} value={v.version}>
                    v{v.version} ({v.health_score ?? "N/A"})
                  </option>
                ))}
              </select>
              <Button size="sm" onClick={handleCompare} disabled={comparing || from === to} className="shrink-0">
                {comparing ? "..." : "Compare"}
              </Button>
            </div>

            {result && (
              <div className="space-y-3 rounded-lg border p-4">
                <p className="text-sm text-muted-foreground">{result.summary as string}</p>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg bg-muted/30 p-3">
                    <p className="text-xs text-muted-foreground">Health Change</p>
                    <div className="mt-1 flex items-center gap-1">
                      {renderDelta(result.health_change)}
                      <span className="text-lg font-bold">
                        {result.health_change !== null && result.health_change !== undefined
                          ? `${Number(result.health_change) > 0 ? "+" : ""}${Number(result.health_change).toFixed(1)}`
                          : "N/A"}
                      </span>
                    </div>
                  </div>
                  <div className="rounded-lg bg-muted/30 p-3">
                    <p className="text-xs text-muted-foreground">Risk Change</p>
                    <div className="mt-1 flex items-center gap-1">
                      {renderDelta(result.risk_change)}
                      <span className="text-lg font-bold">
                        {result.risk_change !== null && result.risk_change !== undefined
                          ? `${Number(result.risk_change) > 0 ? "+" : ""}${Number(result.risk_change).toFixed(1)}`
                          : "N/A"}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}
