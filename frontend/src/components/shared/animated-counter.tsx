"use client";

import * as React from "react";

import { cn } from "@/lib/utils";

interface AnimatedCounterProps {
  value: number;
  duration?: number;
  decimals?: number;
  suffix?: string;
  prefix?: string;
  className?: string;
  formatter?: (value: number) => string;
}

export function AnimatedCounter({ value, duration = 800, decimals = 0, suffix = "", prefix = "", className, formatter }: AnimatedCounterProps) {
  const [display, setDisplay] = React.useState(0);
  const displayRef = React.useRef(0);

  React.useEffect(() => {
    const start = displayRef.current;
    const end = value;
    const startTime = performance.now();

    function animate(currentTime: number) {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = start + (end - start) * eased;
      displayRef.current = current;
      setDisplay(current);
      if (progress < 1) requestAnimationFrame(animate);
    }

    requestAnimationFrame(animate);
  }, [value, duration]);

  const formatted = formatter ? formatter(display) : display.toFixed(decimals);

  return (
    <span className={cn("tabular-nums", className)}>
      {prefix}{formatted}{suffix}
    </span>
  );
}
