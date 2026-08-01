"use client";

import { BarChart } from "lucide-react";
import * as React from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";

interface ConfidenceChartProps {
  data: { range: string; count: number }[];
}

export function ConfidenceChart({ data }: ConfidenceChartProps) {
  const maxCount = Math.max(...data.map((d) => d.count), 1);

  if (data.length === 0) {
    return (
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <BarChart className="h-4 w-4 text-primary" />
            <CardTitle className="text-sm">Confidence Distribution</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center py-6 text-muted-foreground">
            <p className="text-xs">No data</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <BarChart className="h-4 w-4 text-primary" />
          <CardTitle className="text-sm">Confidence Distribution</CardTitle>
        </div>
      </CardHeader>
      <CardContent>
        <div className="flex items-end justify-between gap-1.5" style={{ height: 120 }}>
          {data.map((item) => {
            const height = (item.count / maxCount) * 100;
            const color =
              item.range.includes("90") || item.range.includes("80") ? "bg-green-500" :
              item.range.includes("70") || item.range.includes("60") ? "bg-yellow-500" :
              "bg-red-400";
            return (
              <div key={item.range} className="flex flex-1 flex-col items-center gap-1">
                <span className="text-[8px] text-muted-foreground">{item.count}</span>
                <div
                  className={`w-full rounded-t ${color} transition-all`}
                  style={{ height: `${Math.max(height, 4)}%` }}
                />
                <span className="text-[7px] text-muted-foreground">{item.range}</span>
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}
