import { create } from "zustand";

interface UIState {
  sidebarOpen: boolean;
  sidebarCollapsed: boolean;
  isMobile: boolean;
  theme: "light" | "dark" | "system";
  activePage: string;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  toggleSidebarCollapsed: () => void;
  setIsMobile: (mobile: boolean) => void;
  setTheme: (theme: "light" | "dark" | "system") => void;
  setActivePage: (page: string) => void;
}

export const useUIStore = create<UIState>((set) => ({
  sidebarOpen: typeof window !== "undefined" ? window.innerWidth >= 768 : true,
  sidebarCollapsed:
    typeof window !== "undefined" ? window.localStorage.getItem("sidebar-collapsed") === "1" : false,
  isMobile: typeof window !== "undefined" ? window.innerWidth < 768 : false,
  theme: "system",
  activePage: "dashboard",
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
  toggleSidebarCollapsed: () =>
    set((state) => {
      const next = !state.sidebarCollapsed;
      if (typeof window !== "undefined") {
        window.localStorage.setItem("sidebar-collapsed", next ? "1" : "0");
      }
      return { sidebarCollapsed: next };
    }),
  setIsMobile: (isMobile) => set({ isMobile, sidebarOpen: isMobile ? false : true }),
  setTheme: (theme) => set({ theme }),
  setActivePage: (activePage) => set({ activePage }),
}));
