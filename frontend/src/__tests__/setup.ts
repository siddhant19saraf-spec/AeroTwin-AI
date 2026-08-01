import "@testing-library/jest-dom";
import { cleanup } from "@testing-library/react";
import React from "react";
import { vi } from "vitest";
import { afterEach } from "vitest";

// Next.js 15 App Router requires an active router context for useRouter().
// Tests render components without <AppRouterContext.Provider>, so provide
// the full next/navigation surface with a stable mock.
vi.mock("next/navigation", () => {
  const push = vi.fn();
  const replace = vi.fn();
  const back = vi.fn();
  const prefetch = vi.fn();
  const refresh = vi.fn();
  return {
    useRouter: () => ({ push, replace, back, prefetch, refresh }),
    usePathname: () => "/dashboard",
    useSearchParams: () => new URLSearchParams(),
    useParams: () => ({}),
  };
});

vi.mock("next/link", () => ({
  default: ({ href, children, ...props }: { href: string; children: React.ReactNode }) =>
    React.createElement(
      "a",
      { href: typeof href === "string" ? href : "#", ...props },
      children
    ),
}));

afterEach(() => {
  cleanup();
});
