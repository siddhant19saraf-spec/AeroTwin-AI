"use client";

import {
  FileText,
  Download,
  Eye,
  Plus,
  RefreshCw,
} from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import {
  useExecutiveReports,
  useGenerateReport,
  type ReportRecord,
} from "@/hooks/use-executive";
import { cn } from "@/lib/utils";

const typeColors: Record<string, string> = {
  inspection: "bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400",
  executive: "bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-400",
  maintenance: "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400",
  compliance: "bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-400",
  fleet: "bg-cyan-100 text-cyan-800 dark:bg-cyan-900/30 dark:text-cyan-400",
  mission: "bg-indigo-100 text-indigo-800 dark:bg-indigo-900/30 dark:text-indigo-400",
};

function formatBytes(bytes: number | null): string {
  if (!bytes) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1048576).toFixed(1)} MB`;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export default function ReportsPage() {
  const [page, setPage] = useState(1);
  const [filter, setFilter] = useState<string | undefined>();
  const { data, isLoading, refetch } = useExecutiveReports(page, 15, filter);
  const generateReport = useGenerateReport();

  const handleGenerate = (type: string) => {
    generateReport.mutate(
      { report_type: type, background: true },
      {
        onSuccess: () => {
          toast.success(`Report generation queued: ${type}`);
          refetch();
        },
        onError: () => toast.error("Failed to generate report"),
      },
    );
  };

  const reports = data?.items || [];
  const types = ["inspection", "mission", "maintenance", "executive", "compliance", "fleet"];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports Center"
        description="Generate, view, and download infrastructure reports"
        actions={
          <div className="flex gap-2">
            <Button size="sm" variant="outline" onClick={() => refetch()} disabled={isLoading}>
              <RefreshCw className={cn("mr-1 h-3.5 w-3.5", isLoading && "animate-spin")} />
              Refresh
            </Button>
          </div>
        }
      />

      <div className="flex flex-wrap gap-2">
        <button
          onClick={() => setFilter(undefined)}
          className={cn(
            "rounded-md px-3 py-1.5 text-xs font-medium transition-colors",
            !filter ? "bg-primary text-primary-foreground" : "border bg-card text-muted-foreground hover:bg-muted",
          )}
        >
          All
        </button>
        {types.map((t) => (
          <button
            key={t}
            onClick={() => setFilter(t)}
            className={cn(
              "rounded-md px-3 py-1.5 text-xs font-medium capitalize transition-colors",
              filter === t ? "bg-primary text-primary-foreground" : "border bg-card text-muted-foreground hover:bg-muted",
            )}
          >
            {t}
          </button>
        ))}
      </div>

      {isLoading ? (
        <div className="flex h-48 items-center justify-center text-sm text-muted-foreground">
          Loading reports...
        </div>
      ) : reports.length === 0 ? (
        <div className="flex h-48 flex-col items-center justify-center gap-3 border border-dashed rounded-lg">
          <FileText className="h-8 w-8 text-muted-foreground" />
          <div className="text-center">
            <p className="text-sm font-medium">No reports found</p>
            <p className="text-xs text-muted-foreground">Generate your first report to get started</p>
          </div>
          <div className="flex gap-2">
            {types.slice(0, 3).map((t) => (
              <button
                key={t}
                onClick={() => handleGenerate(t)}
                disabled={generateReport.isPending}
                className="rounded-md border bg-card px-3 py-1.5 text-xs font-medium capitalize hover:bg-muted disabled:opacity-50"
              >
                <Plus className="mr-1 inline h-3 w-3" />
                {t}
              </button>
            ))}
          </div>
        </div>
      ) : (
        <div className="rounded-lg border bg-card">
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b bg-muted/50 text-left text-muted-foreground">
                  <th className="px-4 py-3 font-medium">Title</th>
                  <th className="px-4 py-3 font-medium">Type</th>
                  <th className="px-4 py-3 font-medium">Generated</th>
                  <th className="px-4 py-3 font-medium">Size</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {reports.map((report: ReportRecord) => (
                  <tr key={report.id} className="border-b last:border-0 hover:bg-muted/30">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <FileText className="h-3.5 w-3.5 text-muted-foreground" />
                        <span className="font-medium">{report.title}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span className={cn("rounded-full px-2 py-0.5 text-[10px] font-medium capitalize", typeColors[report.type])}>
                        {report.type}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">{formatDate(report.generated_at)}</td>
                    <td className="px-4 py-3 text-muted-foreground">{formatBytes(report.file_size_bytes)}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex justify-end gap-1">
                        <button className="rounded p-1 hover:bg-muted" title="View">
                          <Eye className="h-3.5 w-3.5 text-muted-foreground" />
                        </button>
                        <button className="rounded p-1 hover:bg-muted" title="Download">
                          <Download className="h-3.5 w-3.5 text-muted-foreground" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {data && data.pages > 1 && (
            <div className="flex items-center justify-between border-t px-4 py-3">
              <span className="text-xs text-muted-foreground">
                Page {data.page} of {data.pages} ({data.total} reports)
              </span>
              <div className="flex gap-1">
                <button
                  onClick={() => setPage(Math.max(1, page - 1))}
                  disabled={page === 1}
                  className="rounded border px-2 py-1 text-xs hover:bg-muted disabled:opacity-50"
                >
                  Prev
                </button>
                <button
                  onClick={() => setPage(Math.min(data.pages, page + 1))}
                  disabled={page >= data.pages}
                  className="rounded border px-2 py-1 text-xs hover:bg-muted disabled:opacity-50"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
