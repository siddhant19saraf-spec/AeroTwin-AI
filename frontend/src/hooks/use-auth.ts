"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo } from "react";
import { create } from "zustand";

import type { User } from "@/types";

const SESSION_TIMEOUT_MS = 15 * 60 * 1000;

const ACTIVITY_EVENTS = [
  "pointerdown",
  "keydown",
  "mousemove",
  "touchstart",
  "scroll",
];

interface AuthState {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  setUser: (user: User | null) => void;
  setLoading: (loading: boolean) => void;
  logout: () => void;
}

const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isLoading: true,
  isAuthenticated: false,
  setUser: (user) => set({ user, isAuthenticated: !!user, isLoading: false }),
  setLoading: (isLoading) => set({ isLoading }),
  logout: () => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("user");
    document.cookie = "refresh_token=; Max-Age=0; path=/;";
    set({ user: null, isAuthenticated: false, isLoading: false });
  },
}));

export function useAuth() {
  const store = useAuthStore();
  const router = useRouter();
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const logoutAction = useAuthStore((s) => s.logout);

  const hasRole = useCallback(
    (requiredRole: string[]) => {
      if (!store.user) return false;
      return requiredRole.includes(store.user.role);
    },
    [store.user],
  );

  const logout = useCallback(() => {
    store.logout();
    router.push("/login");
  }, [store, router]);

  useEffect(() => {
    if (!isAuthenticated) return;

    let timer: ReturnType<typeof setTimeout> | undefined;

    const resetIdleTimer = () => {
      if (timer) clearTimeout(timer);
      timer = setTimeout(() => {
        logoutAction();
        router.push("/login");
      }, SESSION_TIMEOUT_MS);
    };

    ACTIVITY_EVENTS.forEach((event) =>
      window.addEventListener(event, resetIdleTimer, { passive: true }),
    );
    resetIdleTimer();

    return () => {
      if (timer) clearTimeout(timer);
      ACTIVITY_EVENTS.forEach((event) =>
        window.removeEventListener(event, resetIdleTimer),
      );
    };
  }, [isAuthenticated, logoutAction, router]);

  return useMemo(
    () => ({
      ...store,
      hasRole,
      logout,
    }),
    [store, hasRole, logout],
  );
}
