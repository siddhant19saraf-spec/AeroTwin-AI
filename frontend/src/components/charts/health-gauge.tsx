"use client";

import * as React from "react";

import { cn } from "@/lib/utils";

interface HealthGaugeProps {
  value: number;
  label: string;
  size?: "sm" | "md" | "lg";
  showLabel?: boolean;
}

const sizeConfig = {
  sm: { size: 80, strokeWidth: 6, fontSize: 14 },
  md: { size: 120, strokeWidth: 8, fontSize: 20 },
  lg: { size: 160, strokeWidth: 10, fontSize: 26 },
};

function getColor(value: number): string {
  if (value > 75) return "#22c55e";
  if (value > 50) return "#eab308";
  if (value > 25) return "#f97316";
  return "#ef4444";
}

function getTrackColor(value: number): string {
  if (value > 75) return "#22c55e20";
  if (value > 50) return "#eab30820";
  if (value > 25) return "#f9731620";
  return "#ef444420";
}

export function HealthGauge({ value, label, size = "md", showLabel = true }: HealthGaugeProps) {
  const { size: svgSize, strokeWidth, fontSize } = sizeConfig[size];
  const radius = (svgSize - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const center = svgSize / 2;

  const [offset, setOffset] = React.useState(circumference);

  React.useEffect(() => {
    const timer = requestAnimationFrame(() => {
      setOffset(circumference - (Math.min(Math.max(value, 0), 100) / 100) * circumference);
    });
    return () => cancelAnimationFrame(timer);
  }, [value, circumference]);

  const clampedValue = Math.min(Math.max(value, 0), 100);
  const color = getColor(clampedValue);
  const trackColor = getTrackColor(clampedValue);

  return (
    <div className={cn("flex flex-col items-center gap-1")}>
      <svg width={svgSize} height={svgSize} className="drop-shadow-lg">
        <circle
          cx={center}
          cy={center}
          r={radius}
          fill="none"
          stroke={trackColor}
          strokeWidth={strokeWidth}
        />
        <circle
          cx={center}
          cy={center}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform={`rotate(-90 ${center} ${center})`}
          className="transition-all duration-1000 ease-out"
        />
        <text
          x={center}
          y={center}
          textAnchor="middle"
          dominantBaseline="central"
          fontSize={fontSize}
          fontWeight={700}
          fill={color}
          className="transition-colors duration-500"
        >
          {Math.round(clampedValue)}%
        </text>
      </svg>
      {showLabel && <span className="text-xs font-medium text-muted-foreground">{label}</span>}
    </div>
  );
}
