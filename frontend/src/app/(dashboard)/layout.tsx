"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { DashboardShell } from "@/components/layout/dashboard-shell";
import { useAuth } from "@/hooks/use-auth";
import type { User } from "@/types";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { setUser } = useAuth();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const token = sessionStorage.getItem("access_token");
    if (!token) {
      router.replace("/login");
      return;
    }
    const stored = sessionStorage.getItem("user");
    if (stored) {
      try {
        setUser(JSON.parse(stored) as User);
      } catch {
        sessionStorage.removeItem("access_token");
        sessionStorage.removeItem("user");
        router.replace("/login");
        return;
      }
    }
    setReady(true);
  }, [router, setUser]);

  if (!ready) return null;

  return <DashboardShell>{children}</DashboardShell>;
}
