import { Rocket } from "lucide-react";

import { CardSkeleton, Skeleton } from "@/components/ui/skeleton";

export default function RootLoading() {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <div className="flex h-16 items-center border-b border-border px-6">
        <div className="flex items-center gap-2.5">
          <div className="flex size-9 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-gemini text-white">
            <Rocket className="size-4" />
          </div>
          <Skeleton className="h-4 w-32" />
        </div>
        <div className="ml-auto flex items-center gap-3">
          <Skeleton className="h-9 w-56 rounded-full" />
          <Skeleton className="size-9 rounded-full" />
        </div>
      </div>

      <div className="flex flex-1">
        <div className="hidden w-[260px] shrink-0 space-y-3 border-r border-border p-4 md:block">
          <Skeleton className="h-4 w-20" />
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="flex items-center gap-3">
              <Skeleton className="size-8 rounded-full" />
              <Skeleton className="h-3.5 flex-1" />
            </div>
          ))}
        </div>

        <main className="flex-1 p-6 md:p-8">
          <div className="mx-auto max-w-6xl space-y-6">
            <div className="flex items-center justify-between">
              <div className="space-y-2">
                <Skeleton className="h-5 w-40" />
                <Skeleton className="h-3 w-64" />
              </div>
              <Skeleton className="h-10 w-28 rounded-full" />
            </div>
            <CardSkeleton />
            <div className="grid gap-4 md:grid-cols-2">
              <CardSkeleton />
              <CardSkeleton />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
