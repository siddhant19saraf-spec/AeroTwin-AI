"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ChevronsLeft, ChevronsRight, LogOut, Rocket, Settings } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback } from "react";

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { useAuth } from "@/hooks/use-auth";
import { mainNavItems, secondaryNavItems } from "@/lib/constants/navigation";
import { cn } from "@/lib/utils";
import { useUIStore } from "@/stores/ui-store";

function NavLink({
  href,
  label,
  icon: Icon,
  active,
  collapsed,
  onNavigate,
}: {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  active: boolean;
  collapsed: boolean;
  onNavigate: () => void;
}) {
  const item = (
    <Link
      href={href}
      onClick={onNavigate}
      aria-current={active ? "page" : undefined}
      className={cn(
        "group relative flex items-center gap-3 rounded-full py-2.5 text-sm font-medium transition-all duration-200",
        collapsed ? "justify-center px-0" : "px-4",
        active
          ? "text-white"
          : "text-muted-foreground hover:bg-secondary hover:text-foreground",
      )}
    >
      {active && (
        <motion.span
          layoutId="sidebar-active-pill"
          transition={{ type: "spring", stiffness: 400, damping: 32 }}
          className="absolute inset-0 rounded-full bg-gradient-to-r from-primary to-primary/90 shadow-google"
        />
      )}
      <motion.span
        animate={{ scale: active ? 1.08 : 1 }}
        transition={{ duration: 0.2 }}
        className={cn(
          "relative z-10 flex size-5 shrink-0 items-center justify-center",
          !active && "text-muted-foreground group-hover:text-foreground",
        )}
      >
        <Icon className="size-5" />
      </motion.span>
      <AnimatePresence initial={false}>
        {!collapsed && (
          <motion.span
            initial={{ opacity: 0, width: 0 }}
            animate={{ opacity: 1, width: "auto" }}
            exit={{ opacity: 0, width: 0 }}
            transition={{ duration: 0.15 }}
            className="relative z-10 truncate"
          >
            {label}
          </motion.span>
        )}
      </AnimatePresence>
    </Link>
  );

  if (!collapsed) return item;

  return (
    <Tooltip delayDuration={0}>
      <TooltipTrigger asChild>{item}</TooltipTrigger>
      <TooltipContent side="right" className="ml-2">
        {label}
      </TooltipContent>
    </Tooltip>
  );
}

export function Sidebar() {
  const pathname = usePathname();
  const sidebarOpen = useUIStore((s) => s.sidebarOpen);
  const collapsed = useUIStore((s) => s.sidebarCollapsed);
  const setSidebarOpen = useUIStore((s) => s.setSidebarOpen);
  const toggleSidebarCollapsed = useUIStore((s) => s.toggleSidebarCollapsed);
  const { user, logout } = useAuth();

  const isActive = useCallback(
    (href: string) => {
      if (href === "/dashboard") return pathname === "/dashboard";
      return pathname.startsWith(href);
    },
    [pathname],
  );

  const initials = user?.display_name
    ? user.display_name.split(" ").map((n) => n[0]).join("").toUpperCase().slice(0, 2)
    : "U";

  const renderNavItem = (item: { label: string; href: string; icon: React.ComponentType<{ className?: string }> }) => (
    <NavLink
      key={item.href}
      href={item.href}
      label={item.label}
      icon={item.icon}
      active={isActive(item.href)}
      collapsed={collapsed}
      onNavigate={() => setSidebarOpen(false)}
    />
  );

  return (
    <TooltipProvider delayDuration={200}>
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/20 backdrop-blur-[2px] md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex flex-col border-r border-border bg-card transition-[width,transform] duration-300 ease-in-out",
          collapsed ? "w-[76px]" : "w-[var(--sidebar-width)]",
          sidebarOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0",
        )}
      >
        {/* Logo */}
        <div className="flex h-16 shrink-0 items-center gap-3 border-b border-border px-5">
          <div className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-gemini text-white shadow-google">
            <Rocket className="size-4" />
          </div>
          <AnimatePresence initial={false}>
            {!collapsed && (
              <motion.div
                initial={{ opacity: 0, width: 0 }}
                animate={{ opacity: 1, width: "auto" }}
                exit={{ opacity: 0, width: 0 }}
                transition={{ duration: 0.15 }}
                className="flex flex-col leading-tight"
              >
                <span className="whitespace-nowrap text-base font-semibold tracking-tight text-foreground">
                  AeroTwin AI
                </span>
                <span className="whitespace-nowrap text-[10px] font-medium text-muted-foreground">
                  Autonomous Infrastructure
                </span>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Navigation */}
        <div className="flex-1 overflow-y-auto overflow-x-hidden px-3 py-4 scrollbar-thin">
          <AnimatePresence initial={false}>
            {!collapsed && (
              <motion.p
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="mb-1 px-4 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/60"
              >
                Operations
              </motion.p>
            )}
          </AnimatePresence>
          <nav className="flex flex-col gap-0.5">
            {mainNavItems.map(renderNavItem)}
          </nav>

          <AnimatePresence initial={false}>
            {!collapsed && (
              <motion.p
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="mb-1 mt-4 px-4 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/60"
              >
                System
              </motion.p>
            )}
          </AnimatePresence>
          <nav className="flex flex-col gap-0.5">
            {secondaryNavItems.map((item) => {
              if (item.roles && user && !item.roles.includes(user.role)) return null;
              return renderNavItem(item);
            })}
          </nav>
        </div>

        {/* Collapse toggle */}
        <div className="border-t border-border px-3 py-2">
          <button
            type="button"
            onClick={toggleSidebarCollapsed}
            className={cn(
              "flex w-full items-center gap-3 rounded-full px-4 py-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground",
              collapsed && "justify-center px-0",
            )}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronsRight className="size-5" /> : <ChevronsLeft className="size-5" />}
            {!collapsed && <span>Collapse</span>}
          </button>
        </div>

        {/* User */}
        <div className="border-t border-border p-3">
          <div
            className={cn(
              "flex items-center gap-3 rounded-2xl p-2 transition-colors hover:bg-secondary",
              collapsed && "justify-center",
            )}
          >
            <Avatar className="size-9 shrink-0">
              <AvatarImage src={user?.avatar_url ?? undefined} alt={user?.display_name ?? "User"} />
              <AvatarFallback className="bg-gradient-to-br from-primary/20 to-gemini/20 text-xs font-semibold text-primary">
                {initials}
              </AvatarFallback>
            </Avatar>
            <AnimatePresence initial={false}>
              {!collapsed && (
                <motion.div
                  initial={{ opacity: 0, width: 0 }}
                  animate={{ opacity: 1, width: "auto" }}
                  exit={{ opacity: 0, width: 0 }}
                  transition={{ duration: 0.15 }}
                  className="flex min-w-0 flex-1 flex-col"
                >
                  <span className="truncate text-sm font-medium text-foreground">
                    {user?.display_name ?? "User"}
                  </span>
                  <span className="truncate text-xs capitalize text-muted-foreground">
                    {user?.role?.replace("_", " ") ?? "Loading..."}
                  </span>
                </motion.div>
              )}
            </AnimatePresence>
            {!collapsed && (
              <div className="flex items-center gap-0.5">
<Link
                href="/settings"
                  className="rounded-full p-2 text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground"
                  aria-label="Settings"
                >
                  <Settings className="size-4" />
                </Link>
                <button
                  type="button"
                  onClick={logout}
                  className="rounded-full p-2 text-muted-foreground transition-colors hover:bg-destructive/10 hover:text-destructive"
                  aria-label="Log out"
                >
                  <LogOut className="size-4" />
                </button>
              </div>
            )}
          </div>
        </div>
      </aside>
    </TooltipProvider>
  );
}
