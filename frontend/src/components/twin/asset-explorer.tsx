"use client";

import { ChevronRight, ChevronDown, TowerControl, Cpu, Antenna, Cable, Plug, Camera, Wifi } from "lucide-react";
import { useState } from "react";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/shared/card";
import { Badge } from "@/components/ui/badge";

interface AssetNode {
  id: string;
  name: string;
  type: string;
  status: string;
  children?: AssetNode[];
  metrics?: Record<string, string | number>;
}

const defaultAssets: AssetNode[] = [
  {
    id: "tower-1",
    name: "Tower Structure",
    type: "tower",
    status: "active",
    metrics: { height: "45m", year_installed: "2020" },
    children: [
      {
        id: "ant-1",
        name: "Primary Antenna",
        type: "antenna",
        status: "active",
        metrics: { frequency: "2.4GHz", gain: "18dBi" },
      },
      {
        id: "ant-2",
        name: "Backup Antenna",
        type: "antenna",
        status: "active",
        metrics: { frequency: "5GHz", gain: "15dBi" },
      },
      {
        id: "cable-1",
        name: "Main Feed Cable",
        type: "cable",
        status: "degraded",
        metrics: { length: "50m", signal_loss: "2.1dB" },
      },
      {
        id: "equip-1",
        name: "Base Station Unit",
        type: "equipment",
        status: "active",
        metrics: { power: "500W", temp: "42°C" },
      },
      {
        id: "sensor-1",
        name: "Structural Sensor",
        type: "sensor",
        status: "active",
        metrics: { vibration: "0.02mm", tilt: "0.1°" },
      },
      {
        id: "cam-1",
        name: "Inspection Camera",
        type: "camera",
        status: "active",
        metrics: { resolution: "4K", fps: "30" },
      },
    ],
  },
];

const typeIcons: Record<string, typeof TowerControl> = {
  tower: TowerControl,
  antenna: Antenna,
  cable: Cable,
  equipment: Cpu,
  sensor: Plug,
  camera: Camera,
  default: Wifi,
};

const statusColors: Record<string, string> = {
  active: "bg-success/10 text-success border-success/20",
  degraded: "bg-warning/10 text-warning border-warning/20",
  inactive: "bg-muted text-muted-foreground border-border/50",
  failed: "bg-destructive/10 text-destructive border-destructive/20",
};

interface AssetExplorerProps {
  assets?: AssetNode[];
  onSelect?: (asset: AssetNode) => void;
}

export function AssetExplorer({ assets = defaultAssets, onSelect }: AssetExplorerProps) {
  const [expanded, setExpanded] = useState<Set<string>>(new Set(["tower-1"]));

  const toggle = (id: string) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const renderNode = (node: AssetNode, depth = 0) => {
    const hasChildren = node.children && node.children.length > 0;
    const isExpanded = expanded.has(node.id);
    const Icon = typeIcons[node.type] || typeIcons.default;
    const statusClass = statusColors[node.status] || statusColors.active;

    return (
      <div key={node.id}>
        <button
          onClick={() => {
            if (hasChildren) toggle(node.id);
            onSelect?.(node);
          }}
          className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm transition-colors hover:bg-muted/50"
          style={{ paddingLeft: `${depth * 20 + 12}px` }}
        >
          {hasChildren ? (
            <span className="shrink-0 text-muted-foreground">
              {isExpanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
            </span>
          ) : (
            <span className="w-3.5 shrink-0" />
          )}
          <Icon className="h-4 w-4 shrink-0 text-muted-foreground" />
          <span className="flex-1 truncate">{node.name}</span>
          <Badge variant="outline" className={`shrink-0 border text-[10px] ${statusClass}`}>
            {node.status}
          </Badge>
        </button>
        {hasChildren && isExpanded && node.children!.map((child) => renderNode(child, depth + 1))}
      </div>
    );
  };

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm">Asset Explorer</CardTitle>
      </CardHeader>
      <CardContent className="p-2">
        {assets.map((asset) => renderNode(asset))}
      </CardContent>
    </Card>
  );
}
