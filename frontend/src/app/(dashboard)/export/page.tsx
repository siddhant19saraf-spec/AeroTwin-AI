"use client";

import {
  Download,
  FileText,
  FileSpreadsheet,
  FileJson,
  FileCode,
  Clock,
  CheckCircle2,
  XCircle,
  Loader2,
  Plus,
} from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { useExports, useStartExport, type ExportJob } from "@/hooks/use-executive";
import { cn } from "@/lib/utils";


const formatIcons: Record<string, React.ElementType> = {
  pdf: FileText,
  xlsx: FileSpreadsheet,
  csv: FileCode,
  json: FileJson,
};

const formatLabels: Record<string, string> = {
  pdf: "PDF",
  xlsx: "Excel",
  csv: "CSV",
  json: "JSON",
};

const reportTypes = [
  "inspection",
  "mission",
  "maintenance",
  "executive",
  "compliance",
  "fleet",
];

function ExportJobRow({ job }: { job: ExportJob }) {
  const FormatIcon = formatIcons[job.format] || FileText;
  const statusConfig: Record<string, { icon: React.ElementType; color: string }> = {
    pending: { icon: Clock, color: "text-amber-500" },
    running: { icon: Loader2, color: "text-blue-500 animate-spin" },
    completed: { icon: CheckCircle2, color: "text-green-500" },
    failed: { icon: XCircle, color: "text-red-500" },
  };
  const { icon: StatusIcon, color } = statusConfig[job.status] || statusConfig.pending;

  return (
    <tr className="border-b last:border-0 hover:bg-muted/30">
      <td className="px-4 py-3">
        <div className="flex items-center gap-2">
          <FormatIcon className="h-3.5 w-3.5 text-muted-foreground" />
          <span className="font-medium capitalize">{job.report_type}</span>
        </div>
      </td>
      <td className="px-4 py-3">
        <span className="rounded-full bg-muted px-2 py-0.5 text-[10px] font-medium uppercase">
          {formatLabels[job.format] || job.format}
        </span>
      </td>
      <td className="px-4 py-3">
        <div className="flex items-center gap-1.5">
          <StatusIcon className={cn("h-3.5 w-3.5", color)} />
          <StatusBadge
            status={job.status === "completed" ? "completed" : job.status === "failed" ? "failed" : job.status === "running" ? "in_progress" : "pending"}
          />
        </div>
      </td>
      <td className="px-4 py-3 text-xs text-muted-foreground">
        {job.file_size_bytes ? `${(job.file_size_bytes / 1048576).toFixed(1)} MB` : "—"}
      </td>
      <td className="px-4 py-3 text-xs text-muted-foreground">
        {job.completed_at ? new Date(job.completed_at).toLocaleString() : "—"}
      </td>
      <td className="px-4 py-3 text-right">
        {job.status === "completed" && (
          <button className="rounded p-1 hover:bg-muted" title="Download">
            <Download className="h-3.5 w-3.5 text-muted-foreground" />
          </button>
        )}
      </td>
    </tr>
  );
}

export default function ExportCenterPage() {
  const [showCreate, setShowCreate] = useState(false);
  const [reportType, setReportType] = useState("executive");
  const [format, setFormat] = useState("pdf");
  const { data: jobs, isLoading, refetch } = useExports(30);
  const startExport = useStartExport();

  const handleCreate = () => {
    startExport.mutate(
      { report_type: reportType, format },
      {
        onSuccess: () => {
          toast.success("Export job started");
          setShowCreate(false);
          refetch();
        },
        onError: () => toast.error("Failed to start export"),
      },
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Export Center"
        description="Generate and download fleet reports in PDF, Excel, CSV, or JSON"
        actions={
          <button
            onClick={() => setShowCreate(!showCreate)}
            className="rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary/90"
          >
            <Plus className="mr-1 inline h-3.5 w-3.5" />
            New Export
          </button>
        }
      />

      {showCreate && (
        <div className="rounded-lg border bg-card p-4">
          <h3 className="mb-3 text-sm font-semibold">Create Export</h3>
          <div className="flex flex-wrap items-end gap-3">
            <div>
              <label className="mb-1 block text-[10px] font-medium uppercase text-muted-foreground">Report Type</label>
              <select
                value={reportType}
                onChange={(e) => setReportType(e.target.value)}
                className="rounded-md border bg-background px-3 py-1.5 text-xs"
              >
                {reportTypes.map((t) => (
                  <option key={t} value={t} className="capitalize">{t}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[10px] font-medium uppercase text-muted-foreground">Format</label>
              <select
                value={format}
                onChange={(e) => setFormat(e.target.value)}
                className="rounded-md border bg-background px-3 py-1.5 text-xs"
              >
                <option value="pdf">PDF</option>
                <option value="xlsx">Excel (XLSX)</option>
                <option value="csv">CSV</option>
                <option value="json">JSON</option>
              </select>
            </div>
            <button
              onClick={handleCreate}
              disabled={startExport.isPending}
              className="rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
            >
              {startExport.isPending ? "Starting..." : "Start Export"}
            </button>
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="flex h-48 items-center justify-center text-sm text-muted-foreground">
          Loading export jobs...
        </div>
      ) : !jobs || jobs.length === 0 ? (
        <div className="flex h-48 flex-col items-center justify-center gap-3 border border-dashed rounded-lg">
          <Download className="h-8 w-8 text-muted-foreground" />
          <div className="text-center">
            <p className="text-sm font-medium">No export jobs</p>
            <p className="text-xs text-muted-foreground">Create an export to generate a downloadable report</p>
          </div>
        </div>
      ) : (
        <div className="rounded-lg border bg-card">
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b bg-muted/50 text-left text-muted-foreground">
                  <th className="px-4 py-3 font-medium">Report Type</th>
                  <th className="px-4 py-3 font-medium">Format</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Size</th>
                  <th className="px-4 py-3 font-medium">Completed</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {jobs.map((job: ExportJob) => (
                  <ExportJobRow key={job.id} job={job} />
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
