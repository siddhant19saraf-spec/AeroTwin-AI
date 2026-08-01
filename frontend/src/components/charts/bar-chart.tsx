"use client";

import * as React from "react";

import { cn } from "@/lib/utils";

interface BarDataPoint {
  label: string;
  value: number;
  color?: string;
}

interface BarChartProps {
  data: BarDataPoint[];
  height?: number;
  className?: string;
}

export function BarChart({ data, height = 200, className }: BarChartProps) {
  const [animated, setAnimated] = React.useState(false);

  React.useEffect(() => {
    const timer = requestAnimationFrame(() => setAnimated(true));
    return () => cancelAnimationFrame(timer);
  }, []);

  if (!data || data.length === 0) {
    return (
      <div
        className={cn("flex items-center justify-center rounded-lg border border-dashed text-sm text-muted-foreground", className)}
        style={{ height }}
      >
        No chart data available
      </div>
    );
  }

  const maxValue = Math.max(...data.map((d) => d.value), 1);
  const width = 600;
  const padding = { top: 16, right: 16, bottom: 32, left: 0 };
  const chartWidth = width - padding.left - padding.right;
  const chartHeight = height - padding.top - padding.bottom;
  const barWidth = Math.max(8, chartWidth / data.length - 8);

  return (
    <div className={cn("w-full", className)}>
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full" preserveAspectRatio="xMidYMid meet">
        {data.map((d, i) => {
          const barHeight = (d.value / maxValue) * chartHeight;
          const x = padding.left + (i / data.length) * chartWidth + (chartWidth / data.length - barWidth) / 2;
          const y = padding.top + chartHeight - barHeight;
          const fill = d.color || "hsl(var(--primary))";

          return (
            <g key={i}>
              <rect
                x={x}
                y={animated ? y : padding.top + chartHeight}
                width={barWidth}
                height={animated ? barHeight : 0}
                rx={3}
                ry={3}
                fill={fill}
                className="transition-all duration-700 ease-out"
                style={{ transitionDelay: `${i * 60}ms` }}
              />
              <text
                x={x + barWidth / 2}
                y={padding.top + chartHeight + 16}
                textAnchor="middle"
                fontSize="9"
                fill="hsl(var(--muted-foreground))"
              >
                {d.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
