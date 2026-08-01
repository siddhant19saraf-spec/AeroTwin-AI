import { cn } from "@/lib/utils";

interface RiskHeatmapData {
  category: string;
  value: number;
  count: number;
}

interface RiskHeatmapProps {
  data: RiskHeatmapData[];
  className?: string;
}

function getBarColor(value: number): string {
  if (value >= 80) return "bg-destructive";
  if (value >= 60) return "bg-warning";
  if (value >= 40) return "bg-warning/70";
  if (value >= 20) return "bg-success/70";
  return "bg-success";
}

export function RiskHeatmap({ data, className }: RiskHeatmapProps) {
  if (!data || data.length === 0) {
    return (
      <div className={cn("flex items-center justify-center rounded-3xl border border-dashed p-8 text-sm text-muted-foreground", className)}>
        No risk data available
      </div>
    );
  }

  const maxValue = Math.max(...data.map((d) => d.value), 1);

  return (
    <div className={cn("space-y-3", className)}>
      {data.map((item) => {
        const width = (item.value / maxValue) * 100;
        return (
          <div key={item.category} className="space-y-1">
            <div className="flex items-center justify-between text-sm">
              <span className="font-medium text-foreground">{item.category}</span>
              <span className="text-muted-foreground tabular-nums">{item.count} items</span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-secondary">
              <div
                className={cn("h-full rounded-full transition-all duration-500 ease-out", getBarColor(item.value))}
                style={{ width: `${width}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
