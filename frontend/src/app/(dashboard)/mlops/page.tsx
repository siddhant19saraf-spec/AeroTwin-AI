"use client";

import {
  Activity,
  AlertTriangle,
  ArrowLeftRight,
  Boxes,
  BrainCircuit,
  CheckCircle2,
  Database,
  GitCompareArrows,
  Play,
  Rocket,
  RotateCcw,
  Send,
  XCircle,
} from "lucide-react";
import { useState } from "react";

import {
  useAskMLOpsAdvisor,
  useCancelTrainingJob,
  useCompareModels,
  useCreateDataset,
  useCreateDeployment,
  useDeployments,
  useEvaluateModel,
  useFeedback,
  useMLDatasets,
  useMLModels,
  useModelMonitoring,
  useMonitoringHistory,
  useRollbackModel,
  useRunDriftCheck,
  useRunTrainingJob,
  useSubmitTrainingJob,
  useTrainingJobs,
  useUpdateDatasetStatus,
  useUpdateModelState,
  type DriftReport,
  type ModelCompare,
} from "@/hooks/use-mlops";

const STATE_STYLES: Record<string, string> = {
  experimental: "bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-400",
  staging: "bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-400",
  production: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-400",
  deprecated: "bg-gray-200 text-gray-700 dark:bg-gray-800 dark:text-gray-400",
  archived: "bg-gray-200 text-gray-700 dark:bg-gray-800 dark:text-gray-400",
};

const STATUS_STYLES: Record<string, string> = {
  ok: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-400",
  warning: "bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-400",
  critical: "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400",
};

const TABS = [
  { id: "models", label: "Model Registry", icon: Boxes },
  { id: "training", label: "Training", icon: BrainCircuit },
  { id: "monitoring", label: "Drift Monitoring", icon: Activity },
  { id: "feedback", label: "Feedback Loop", icon: CheckCircle2 },
  { id: "advisor", label: "MLOps Advisor", icon: Send },
];

export default function MLOpsPage() {
  const [tab, setTab] = useState("models");

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">MLOps & Model Lifecycle</h1>
          <p className="text-sm text-muted-foreground">
            Enterprise AI lifecycle: registry, training, deployment, drift, and feedback.
          </p>
        </div>
      </div>

      <div className="flex gap-2 border-b pb-2 overflow-x-auto">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`flex items-center gap-2 rounded-md px-3 py-1.5 text-sm font-medium ${
              tab === t.id
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:bg-accent"
            }`}
          >
            <t.icon className="h-4 w-4" />
            {t.label}
          </button>
        ))}
      </div>

      {tab === "models" && <ModelsTab />}
      {tab === "training" && <TrainingTab />}
      {tab === "monitoring" && <MonitoringTab />}
      {tab === "feedback" && <FeedbackTab />}
      {tab === "advisor" && <AdvisorTab />}
    </div>
  );
}

// ── Models ─────────────────────────────────────────────────────────────

function ModelsTab() {
  const { data: models = [] } = useMLModels();
  const { data: datasets = [] } = useMLDatasets();
  const { data: deployments = [] } = useDeployments();
  const updateState = useUpdateModelState();
  const rollback = useRollbackModel();
  const evaluate = useEvaluateModel();
  const deploy = useCreateDeployment();
  const [selectedForCompare, setSelectedForCompare] = useState<string | null>(null);
  const [compare, setCompare] = useState<ModelCompare | null>(null);
  const [evalResult, setEvalResult] = useState<Record<string, unknown> | null>(null);
  const compareModels = useCompareModels();

  const activeDeployments = deployments.filter((d) => d.is_active);

  const handleCompare = async (modelId: string) => {
    if (!selectedForCompare) {
      setSelectedForCompare(modelId);
      return;
    }
    const res = await compareModels.mutateAsync({ model_id_a: selectedForCompare, model_id_b: modelId });
    setCompare(res);
    setSelectedForCompare(null);
  };

  const handleEvaluate = async (modelId: string) => {
    const res = await evaluate.mutateAsync(modelId);
    setEvalResult(res as Record<string, unknown>);
  };

  const handleDeploy = async (modelId: string, strategy: string, traffic: number) => {
    await deploy.mutateAsync({ model_id: modelId, strategy, traffic_percentage: traffic });
  };

  return (
    <div className="space-y-6">
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-lg border p-4">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold">
            <Rocket className="h-4 w-4" /> Active Deployments
          </h2>
          {activeDeployments.length === 0 ? (
            <p className="text-sm text-muted-foreground">No active deployments.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {activeDeployments.map((d) => (
                <li key={d.id} className="flex items-center justify-between rounded-md bg-accent/50 px-3 py-2">
                  <span>
                    v{d.model_version} · <span className="font-medium">{d.strategy}</span> · {d.traffic_percentage}%
                  </span>
                  <span className="text-muted-foreground">{d.environment}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-lg border p-4">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold">
            <Database className="h-4 w-4" /> Datasets
          </h2>
          {datasets.length === 0 ? (
            <p className="text-sm text-muted-foreground">No datasets registered.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {datasets.slice(0, 5).map((ds) => (
                <li key={ds.id} className="flex items-center justify-between rounded-md bg-accent/50 px-3 py-2">
                  <span>
                    {ds.name}:{ds.version}
                  </span>
                  <span className="text-muted-foreground">
                    {ds.total_examples} samples · {ds.status}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="rounded-lg border">
        <div className="flex items-center justify-between border-b px-4 py-3">
          <h2 className="text-sm font-semibold">Model Registry</h2>
          {selectedForCompare && (
            <span className="text-xs text-muted-foreground">
              Select a second model to compare…
            </span>
          )}
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-xs uppercase text-muted-foreground">
                <th className="px-4 py-2">Model</th>
                <th className="px-4 py-2">Version</th>
                <th className="px-4 py-2">Family</th>
                <th className="px-4 py-2">Task</th>
                <th className="px-4 py-2">State</th>
                <th className="px-4 py-2">Accuracy</th>
                <th className="px-4 py-2">Actions</th>
              </tr>
            </thead>
            <tbody>
              {models.map((m) => (
                <tr key={m.id} className="border-b last:border-0">
                  <td className="px-4 py-2 font-medium">{m.name}</td>
                  <td className="px-4 py-2">{m.version}</td>
                  <td className="px-4 py-2 text-muted-foreground">{m.family}</td>
                  <td className="px-4 py-2 text-muted-foreground">{m.task_type}</td>
                  <td className="px-4 py-2">
                    <span className={`rounded-full px-2 py-0.5 text-xs ${STATE_STYLES[m.state] ?? ""}`}>
                      {m.state}
                    </span>
                  </td>
                  <td className="px-4 py-2">
                    {typeof m.metrics.accuracy === "number"
                      ? `${(m.metrics.accuracy * 100).toFixed(0)}%`
                      : "—"}
                  </td>
                  <td className="px-4 py-2">
                    <div className="flex flex-wrap gap-1">
                      {m.state === "experimental" && (
                        <button
                          onClick={() => updateState.mutate({ modelId: m.id, state: "staging" })}
                          className="rounded bg-amber-100 px-2 py-1 text-xs dark:bg-amber-900/30"
                        >
                          Promote → staging
                        </button>
                      )}
                      {m.state === "staging" && (
                        <button
                          onClick={() => updateState.mutate({ modelId: m.id, state: "production" })}
                          className="rounded bg-emerald-100 px-2 py-1 text-xs dark:bg-emerald-900/30"
                        >
                          Promote → production
                        </button>
                      )}
                      {m.state === "staging" && (
                        <button
                          onClick={() => handleDeploy(m.id, "canary", 10)}
                          className="rounded bg-sky-100 px-2 py-1 text-xs dark:bg-sky-900/30"
                        >
                          Canary 10%
                        </button>
                      )}
                      {m.state === "production" && (
                        <button
                          onClick={() => rollback.mutate(m.id)}
                          className="flex items-center gap-1 rounded bg-red-100 px-2 py-1 text-xs dark:bg-red-900/30"
                        >
                          <RotateCcw className="h-3 w-3" /> Rollback
                        </button>
                      )}
                      <button
                        onClick={() => handleEvaluate(m.id)}
                        className="rounded bg-accent px-2 py-1 text-xs"
                      >
                        Evaluate
                      </button>
                      <button
                        onClick={() => handleCompare(m.id)}
                        className={`flex items-center gap-1 rounded px-2 py-1 text-xs ${
                          selectedForCompare === m.id ? "bg-primary text-primary-foreground" : "bg-accent"
                        }`}
                      >
                        <GitCompareArrows className="h-3 w-3" /> Compare
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {models.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-muted-foreground">
                    No models registered. Run a training job to create one.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {evalResult && (
        <div className="rounded-lg border p-4">
          <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold">
            <ArrowLeftRight className="h-4 w-4" /> Evaluation — {String(evalResult.model_name)}:{String(evalResult.model_version)}
          </h3>
          <p className="text-sm">
            Quality score:{" "}
            <span className="font-semibold">{Number(evalResult.quality_score).toFixed(3)}</span>
          </p>
          <pre className="mt-2 overflow-x-auto rounded bg-muted p-3 text-xs">
            {JSON.stringify(evalResult.metrics, null, 2)}
          </pre>
        </div>
      )}

      {compare && (
        <div className="rounded-lg border p-4">
          <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold">
            <GitCompareArrows className="h-4 w-4" /> Comparison
          </h3>
          <p className="text-sm">{compare.verdict}</p>
          {compare.differences.length > 0 && (
            <table className="mt-2 w-full text-sm">
              <thead>
                <tr className="border-b text-left text-xs uppercase text-muted-foreground">
                  <th className="py-1 pr-4">Metric</th>
                  <th className="py-1 pr-4">A</th>
                  <th className="py-1 pr-4">B</th>
                </tr>
              </thead>
              <tbody>
                {compare.differences.map((d) => (
                  <tr key={d.metric} className="border-b last:border-0">
                    <td className="py-1 pr-4">{d.metric}</td>
                    <td className="py-1 pr-4">{d.a_value}</td>
                    <td className="py-1 pr-4">{d.b_value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}

// ── Training ───────────────────────────────────────────────────────────

const ALGORITHMS = ["lightgbm", "xgboost", "catboost", "random_forest", "hybrid"];

function TrainingTab() {
  const { data: jobs = [] } = useTrainingJobs();
  const { data: datasets = [] } = useMLDatasets();
  const submit = useSubmitTrainingJob();
  const run = useRunTrainingJob();
  const cancel = useCancelTrainingJob();
  const createDataset = useCreateDataset();
  const updateStatus = useUpdateDatasetStatus();

  const [modelName, setModelName] = useState("failure_pred");
  const [algorithm, setAlgorithm] = useState("hybrid");
  const [datasetId, setDatasetId] = useState("");
  const [dsName, setDsName] = useState("");
  const [dsType, setDsType] = useState("inspection_images");
  const [dsExamples, setDsExamples] = useState(1000);

  const readyDatasets = datasets.filter((d) => d.status === "ready");

  const handleSubmit = async () => {
    if (!datasetId) return;
    await submit.mutateAsync({ model_name: modelName, algorithm, dataset_id: datasetId });
  };

  const handleCreateDataset = async () => {
    const ds = await createDataset.mutateAsync({
      name: dsName,
      dataset_type: dsType,
      total_examples: dsExamples,
    });
    await updateStatus.mutateAsync({ datasetId: ds.id, status: "ready" });
    setDsName("");
  };

  return (
    <div className="space-y-6">
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-lg border p-4">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold">
            <Database className="h-4 w-4" /> New Dataset
          </h2>
          <div className="grid grid-cols-2 gap-2 text-sm">
            <input
              value={dsName}
              onChange={(e) => setDsName(e.target.value)}
              placeholder="dataset name (e.g. inspection_images_v4)"
              className="col-span-2 rounded border bg-background px-3 py-2"
            />
            <select value={dsType} onChange={(e) => setDsType(e.target.value)} className="rounded border bg-background px-3 py-2">
              {["inspection_images", "annotated_images", "telemetry", "maintenance_history", "twin_snapshots"].map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
            <input
              type="number"
              value={dsExamples}
              onChange={(e) => setDsExamples(Number(e.target.value))}
              placeholder="total examples"
              className="rounded border bg-background px-3 py-2"
            />
          </div>
          <button
            onClick={handleCreateDataset}
            disabled={!dsName}
            className="mt-3 rounded bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
          >
            Create & mark ready
          </button>
          <h3 className="mt-4 mb-2 text-xs font-semibold uppercase text-muted-foreground">Datasets</h3>
          <ul className="space-y-1 text-sm">
            {datasets.map((ds) => (
              <li key={ds.id} className="flex items-center justify-between rounded bg-accent/50 px-3 py-1.5">
                <span>{ds.name}:{ds.version} ({ds.total_examples})</span>
                <span className={`rounded-full px-2 py-0.5 text-xs ${ds.status === "ready" ? "bg-emerald-100 dark:bg-emerald-900/30" : "bg-gray-200 dark:bg-gray-800"}`}>
                  {ds.status}
                </span>
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-lg border p-4">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold">
            <BrainCircuit className="h-4 w-4" /> Submit Training Job
          </h2>
          <div className="grid grid-cols-2 gap-2 text-sm">
            <input
              value={modelName}
              onChange={(e) => setModelName(e.target.value)}
              placeholder="model name"
              className="rounded border bg-background px-3 py-2"
            />
            <select value={algorithm} onChange={(e) => setAlgorithm(e.target.value)} className="rounded border bg-background px-3 py-2">
              {ALGORITHMS.map((a) => (
                <option key={a} value={a}>{a}</option>
              ))}
            </select>
            <select
              value={datasetId}
              onChange={(e) => setDatasetId(e.target.value)}
              className="col-span-2 rounded border bg-background px-3 py-2"
            >
              <option value="">— select ready dataset —</option>
              {readyDatasets.map((ds) => (
                <option key={ds.id} value={ds.id}>{ds.name}:{ds.version}</option>
              ))}
            </select>
          </div>
          <button
            onClick={handleSubmit}
            disabled={!datasetId}
            className="mt-3 rounded bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
          >
            Submit job
          </button>
        </div>
      </div>

      <div className="rounded-lg border">
        <div className="border-b px-4 py-3">
          <h2 className="text-sm font-semibold">Training Jobs</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-xs uppercase text-muted-foreground">
                <th className="px-4 py-2">Model</th>
                <th className="px-4 py-2">Algorithm</th>
                <th className="px-4 py-2">Status</th>
                <th className="px-4 py-2">Version</th>
                <th className="px-4 py-2">Accuracy</th>
                <th className="px-4 py-2">Duration</th>
                <th className="px-4 py-2">Actions</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((j) => (
                <tr key={j.id} className="border-b last:border-0">
                  <td className="px-4 py-2 font-medium">{j.model_name}</td>
                  <td className="px-4 py-2 text-muted-foreground">{j.algorithm}</td>
                  <td className="px-4 py-2">
                    <span className={`rounded-full px-2 py-0.5 text-xs ${STATUS_STYLES[j.status] ?? "bg-gray-200 dark:bg-gray-800"}`}>
                      {j.status}
                    </span>
                  </td>
                  <td className="px-4 py-2">{j.model_version ?? "—"}</td>
                  <td className="px-4 py-2">
                    {j.metrics?.accuracy != null ? `${(j.metrics.accuracy * 100).toFixed(0)}%` : "—"}
                  </td>
                  <td className="px-4 py-2 text-muted-foreground">
                    {j.duration_seconds != null ? `${j.duration_seconds}s` : "—"}
                  </td>
                  <td className="px-4 py-2">
                    <div className="flex gap-1">
                      {j.status === "queued" && (
                        <>
                          <button
                            onClick={() => run.mutate(j.id)}
                            className="flex items-center gap-1 rounded bg-emerald-100 px-2 py-1 text-xs dark:bg-emerald-900/30"
                          >
                            <Play className="h-3 w-3" /> Run
                          </button>
                          <button
                            onClick={() => cancel.mutate(j.id)}
                            className="flex items-center gap-1 rounded bg-red-100 px-2 py-1 text-xs dark:bg-red-900/30"
                          >
                            <XCircle className="h-3 w-3" /> Cancel
                          </button>
                        </>
                      )}
                      {j.error_message && (
                        <span className="text-xs text-red-600" title={j.error_message}>
                          <AlertTriangle className="h-3 w-3 inline" />
                        </span>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {jobs.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-muted-foreground">
                    No training jobs yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

// ── Monitoring ─────────────────────────────────────────────────────────

function MonitoringTab() {
  const { data: models = [] } = useMLModels();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const { data: statuses } = useModelMonitoring(selectedId);
  const { data: history = [] } = useMonitoringHistory(selectedId, 25);
  const runCheck = useRunDriftCheck();
  const [report, setReport] = useState<DriftReport | null>(null);

  const selected = selectedId ? models.find((m) => m.id === selectedId) : null;

  const handleCheck = async () => {
    if (!selectedId) return;
    const res = await runCheck.mutateAsync({ modelId: selectedId });
    setReport(res);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <select
          value={selectedId ?? ""}
          onChange={(e) => setSelectedId(e.target.value || null)}
          className="rounded border bg-background px-3 py-2 text-sm"
        >
          <option value="">— select model —</option>
          {models.map((m) => (
            <option key={m.id} value={m.id}>{m.name}:{m.version}</option>
          ))}
        </select>
        <button
          onClick={handleCheck}
          disabled={!selectedId}
          className="rounded bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
        >
          Run drift check
        </button>
      </div>

      {selected && statuses && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(statuses.metrics).map(([type, metric]) => (
            <div key={type} className="rounded-lg border p-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold">{type.replace(/_/g, " ")}</h3>
                <span className={`rounded-full px-2 py-0.5 text-xs ${STATUS_STYLES[metric.status] ?? ""}`}>
                  {metric.status}
                </span>
              </div>
              <p className="mt-2 text-2xl font-bold">{metric.value}</p>
              <p className="text-xs text-muted-foreground">
                threshold: {metric.threshold ?? "—"}
              </p>
            </div>
          ))}
        </div>
      )}

      {report && (
        <div className="rounded-lg border p-4">
          <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold">
            <Activity className="h-4 w-4" /> Drift Report — v{report.model_version}
          </h3>
          <p className="mb-3 text-sm">
            Overall:{" "}
            <span className={`rounded-full px-2 py-0.5 text-xs ${STATUS_STYLES[report.overall_status] ?? ""}`}>
              {report.overall_status}
            </span>
          </p>
          <ul className="space-y-1 text-sm">
            {report.findings.map((f) => (
              <li key={f.name} className="flex justify-between rounded bg-accent/50 px-3 py-1.5">
                <span>{f.name}</span>
                <span className="text-muted-foreground">
                  {f.value} ({f.status})
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="rounded-lg border">
        <div className="border-b px-4 py-3">
          <h2 className="text-sm font-semibold">Metric History</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-xs uppercase text-muted-foreground">
                <th className="px-4 py-2">Type</th>
                <th className="px-4 py-2">Metric</th>
                <th className="px-4 py-2">Value</th>
                <th className="px-4 py-2">Status</th>
                <th className="px-4 py-2">Checked</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.id} className="border-b last:border-0">
                  <td className="px-4 py-2 text-muted-foreground">{h.metric_type}</td>
                  <td className="px-4 py-2">{h.metric_name}</td>
                  <td className="px-4 py-2">{h.value}</td>
                  <td className="px-4 py-2">
                    <span className={`rounded-full px-2 py-0.5 text-xs ${STATUS_STYLES[h.status] ?? ""}`}>
                      {h.status}
                    </span>
                  </td>
                  <td className="px-4 py-2 text-muted-foreground">
                    {new Date(h.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
              {history.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-muted-foreground">
                    No monitoring records for this model yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

// ── Feedback ───────────────────────────────────────────────────────────

function FeedbackTab() {
  const { data: models = [] } = useMLModels();
  const { data: feedback = [] } = useFeedback();

  return (
    <div className="rounded-lg border">
      <div className="border-b px-4 py-3">
        <h2 className="text-sm font-semibold">Human Feedback Loop</h2>
        <p className="text-xs text-muted-foreground">
          Ground-truth labels and ratings fed back into retraining decisions.
        </p>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left text-xs uppercase text-muted-foreground">
              <th className="px-4 py-2">Prediction</th>
              <th className="px-4 py-2">Model</th>
              <th className="px-4 py-2">Rating</th>
              <th className="px-4 py-2">Correct</th>
              <th className="px-4 py-2">Comment</th>
              <th className="px-4 py-2">Resolved</th>
            </tr>
          </thead>
          <tbody>
            {feedback.map((f) => (
              <tr key={f.id} className="border-b last:border-0">
                <td className="px-4 py-2 text-muted-foreground">{f.prediction_id ?? "—"}</td>
                <td className="px-4 py-2">{f.model_version ?? "—"}</td>
                <td className="px-4 py-2">{f.rating != null ? `${f.rating}/5` : "—"}</td>
                <td className="px-4 py-2">{f.is_correct == null ? "—" : f.is_correct ? "Yes" : "No"}</td>
                <td className="px-4 py-2 text-muted-foreground">{f.comment ?? "—"}</td>
                <td className="px-4 py-2">{f.resolved ? "Yes" : "No"}</td>
              </tr>
            ))}
            {feedback.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-6 text-center text-muted-foreground">
                  No feedback recorded yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <p className="border-t px-4 py-2 text-xs text-muted-foreground">
        {models.length} models in registry — feedback can be submitted via{" "}
        <code className="rounded bg-muted px-1">POST /api/v1/mlops/feedback</code>
      </p>
    </div>
  );
}

// ── Advisor ────────────────────────────────────────────────────────────

function AdvisorTab() {
  const [question, setQuestion] = useState(
    "Which production model should I use for failure_probability predictions?",
  );
  const ask = useAskMLOpsAdvisor();
  const [answer, setAnswer] = useState<string | null>(null);

  const handleAsk = async () => {
    const res = await ask.mutateAsync(question);
    setAnswer(res.response);
  };

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="rounded-lg border p-4">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold">
          <BrainCircuit className="h-4 w-4" /> Ask the MLOps Advisor
        </h2>
        <textarea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          rows={4}
          className="w-full rounded border bg-background px-3 py-2 text-sm"
        />
        <button
          onClick={handleAsk}
          disabled={ask.isPending}
          className="mt-3 rounded bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
        >
          {ask.isPending ? "Thinking…" : "Ask"}
        </button>
      </div>
      <div className="rounded-lg border p-4">
        <h2 className="mb-3 text-sm font-semibold">Answer</h2>
        {answer ? (
          <pre className="whitespace-pre-wrap rounded bg-muted p-3 text-xs">{answer}</pre>
        ) : (
          <p className="text-sm text-muted-foreground">
            The advisor resolves models, evaluations, comparisons, and retraining
            recommendations via live registry data. Without model credentials it
            answers from a deterministic registry summary.
          </p>
        )}
      </div>
    </div>
  );
}
