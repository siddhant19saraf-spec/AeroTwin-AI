import {
  LayoutDashboard,
  RadioTower,
  Building2,
  Cpu,
  ScanLine,
  BrainCircuit,
  Navigation,
  Activity,
  FileText,
  BarChart3,
  Bell,
  Settings,
  BarChart,
  Download,
  type LucideIcon,
} from "lucide-react";

import type { Role } from "@/types";

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
  roles?: Role[];
}

export const mainNavItems: NavItem[] = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Executive", href: "/dashboard/executive", icon: BarChart },
  { label: "Fleet Overview", href: "/predictions/fleet", icon: RadioTower },
  { label: "Towers", href: "/towers", icon: Building2 },
  { label: "Digital Twin", href: "/digital-twin", icon: Cpu },
  { label: "Inspections", href: "/inspections", icon: ScanLine },
  { label: "AI Operations", href: "/ai-operations", icon: BrainCircuit },
  { label: "Mission Planner", href: "/mission-planner", icon: Navigation },
  { label: "Predictive Maintenance", href: "/predictions", icon: Activity },
  { label: "MLOps", href: "/mlops", icon: BrainCircuit },
  { label: "Reports", href: "/reports", icon: FileText },
  { label: "Analytics", href: "/analytics", icon: BarChart3 },
  { label: "Exports", href: "/export", icon: Download },
  { label: "Notifications", href: "/notifications", icon: Bell },
];

export const secondaryNavItems: NavItem[] = [
  { label: "Settings", href: "/settings", icon: Settings },
];

export const allNavItems: NavItem[] = [...mainNavItems, ...secondaryNavItems];
