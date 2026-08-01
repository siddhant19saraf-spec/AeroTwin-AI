"use client";

import * as React from "react";

import { cn } from "@/lib/utils";

interface TrendDataPoint {
  label: string;
  value: number;
}

interface TrendChartProps {
  data: TrendDataPoint[];
  height?: number;
  color?: string;
  showGrid?: boolean;
  className?: string;
}

export function TrendChart({
  data,
  height = 200,
  color = "hsl(var(--primary))",
  showGrid = true,
  className,
}: TrendChartProps) {
  const [animated, setAnimated] = React.useState(false);

  React.useEffect(() => {
    const timer = requestAnimationFrame(() => setAnimated(true));
    return () => cancelAnimationFrame(timer);
  }, []);

  if (!data || data.length === 0) {
    return (
      <div
        className={cn("flex items-center justify-center rounded-3xl border border-dashed text-sm text-muted-foreground", className)}
        style={{ height }}
      >
        No trend data available
      </div>
    );
  }

  const width = 600;
  const padding = { top: 16, right: 16, bottom: 32, left: 40 };
  const chartWidth = width - padding.left - padding.right;
  const chartHeight = height - padding.top - padding.bottom;

  const maxValue = Math.max(...data.map((d) => d.value), 1);
  const minValue = Math.min(...data.map((d) => d.value), 0);
  const valueRange = maxValue - minValue || 1;

  const xScale = (i: number) => padding.left + (i / Math.max(data.length - 1, 1)) * chartWidth;
  const yScale = (v: number) => padding.top + chartHeight - ((v - minValue) / valueRange) * chartHeight;

  const linePath = data
    .map((d, i) => `${i === 0 ? "M" : "L"}${xScale(i).toFixed(1)},${yScale(d.value).toFixed(1)}`)
    .join(" ");

  const areaPath =
    linePath +
    ` L${xScale(data.length - 1).toFixed(1)},${(padding.top + chartHeight).toFixed(1)}` +
    ` L${xScale(0).toFixed(1)},${(padding.top + chartHeight).toFixed(1)} Z`;

  const gridLines = showGrid
    ? Array.from({ length: 5 }, (_, i) => {
        const y = padding.top + (chartHeight / 4) * i;
        return { y, label: (maxValue - (valueRange / 4) * i).toFixed(0) };
      })
    : [];

  const fillId = "trend-fill";

  return (
    <div className={cn("w-full", className)}>
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full" preserveAspectRatio="xMidYMid meet">
        <defs>
          <linearGradient id={fillId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.2" />
            <stop offset="100%" stopColor={color} stopOpacity="0.02" />
          </linearGradient>
        </defs>

        {showGrid && gridLines.map((line, i) => (
          <g key={i}>
            <line
              x1={padding.left}
              y1={line.y}
              x2={width - padding.right}
              y2={line.y}
              stroke="hsl(var(--border))"
              strokeWidth="1"
              strokeDasharray="4 4"
              opacity="0.6"
            />
            <text
              x={padding.left - 8}
              y={line.y + 4}
              textAnchor="end"
              fontSize="10"
              fill="hsl(var(--muted-foreground))"
              opacity="0.7"
            >
              {line.label}
            </text>
          </g>
        ))}

        <path
          d={areaPath}
          fill={`url(#${fillId})`}
          className="transition-all duration-700 ease-out"
          style={{ opacity: animated ? 1 : 0 }}
        />

        <path
          d={linePath}
          fill="none"
          stroke={color}
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="transition-all duration-700 ease-out"
          style={{
            strokeDasharray: 2000,
            strokeDashoffset: animated ? 0 : 2000,
          }}
        />

        {data.map((d, i) => (
          <g key={i}>
            <circle
              cx={xScale(i)}
              cy={yScale(d.value)}
              r="3"
              fill="white"
              stroke={color}
              strokeWidth="2"
              className="transition-all duration-300 ease-out"
              style={{ opacity: animated ? 1 : 0 }}
            />
            <text
              x={xScale(i)}
              y={height - 8}
              textAnchor="middle"
              fontSize="9"
              fill="hsl(var(--muted-foreground))"
              opacity="0.7"
            >
              {d.label}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}
