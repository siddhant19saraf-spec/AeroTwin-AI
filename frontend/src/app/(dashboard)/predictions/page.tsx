"use client";

import {
  Activity,
  Brain,
  Cpu,
  AlertTriangle,
  BarChart3,
  Play,
  History,
  Gauge,
  TrendingUp,
} from "lucide-react";
import { useState } from "react";

import { HealthGauge } from "@/components/charts/health-gauge";
import { KpiCard } from "@/components/charts/kpi-card";
import { usePredictAsset, usePredictors } from "@/hooks/use-predictions";
import type { PredictionInput, ComponentPrediction } from "@/types";

const DEFAULT_INPUT: PredictionInput = {
  tower_id: "00000000-0000-0000-0000-000000000000",
  defects: [],
  health_score: 85,
  days_since_last_inspection: 30,
  days_since_last_maintenance: 60,
  overdue_maintenance_count: 0,
  weather_deterioration_factor: 0.1,
  tower_age_years: 8,
};

const PREDICTORS = [
  { id: "statistical", name: "Statistical", description: "Traditional statistical analysis", accuracy: 82 },
  { id: "lightgbm", name: "LightGBM", description: "Gradient boosting framework", accuracy: 89 },
  { id: "xgboost", name: "XGBoost", description: "Optimized gradient boosting", accuracy: 91 },
  { id: "catboost", name: "CatBoost", description: "Categorical boosting algorithm", accuracy: 88 },
  { id: "random_forest", name: "Random Forest", description: "Ensemble learning method", accuracy: 85 },
  { id: "time_series", name: "Time Series", description: "ARIMA/SARIMA forecasting", accuracy: 79 },
  { id: "lstm", name: "LSTM", description: "Long short-term memory network", accuracy: 93 },
  { id: "transformer", name: "Transformer", description: "Attention-based model", accuracy: 94 },
  { id: "hybrid", name: "Hybrid", description: "Ensemble of all models", accuracy: 95 },
];

const FORECAST_INTERVALS = [
  { days: 7, label: "7d" },
  { days: 30, label: "30d" },
  { days: 90, label: "90d" },
  { days: 365, label: "365d" },
];

export default function PredictionsPage() {
  const [input, setInput] = useState<PredictionInput>(DEFAULT_INPUT);
  const [result, setResult] = useState<ComponentPrediction | null>(null);
  const [selectedPredictor, setSelectedPredictor] = useState("hybrid");

  const predictAsset = usePredictAsset();
  const { data: predictors } = usePredictors();

  const handlePredict = async () => {
    try {
      const res = await predictAsset.mutateAsync(input);
      setResult(res);
    } catch {
      // handled by API client toast
    }
  };

  const severityColor = (severity?: string) => {
    switch (severity) {
      case "critical": return "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400";
      case "high": return "bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400";
      case "medium": return "bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400";
      case "low": return "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400";
      default: return "bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-400";
    }
  };

  const rulProgress = result?.rul?.rul_days
    ? Math.min(100, Math.max(0, (result.rul.rul_days / 730) * 100))
    : 0;

  const rulColor = rulProgress > 66 ? "bg-green-500" : rulProgress > 33 ? "bg-yellow-500" : "bg-red-500";

  return (
    <div className="page-container">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="page-header mb-0">
          <h1 className="page-title">Predictive Maintenance</h1>
          <p className="page-subtitle">
            Failure prediction, RUL estimation, and maintenance recommendations.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-all hover:bg-primary/90">
            <Play className="h-4 w-4" />
            Run Fleet Analysis
          </button>
          <button className="inline-flex items-center gap-2 rounded-lg border border-border bg-card px-4 py-2 text-sm font-medium transition-all hover:bg-muted/50">
            <History className="h-4 w-4" />
            View History
          </button>
        </div>
      </div>

      <div className="grid-kpi stagger-children">
        <KpiCard
          title="Active Predictors"
          value={8}
          icon={<Brain className="h-5 w-5" />}
          description="Models currently deployed"
          trend={{ value: 12, label: "vs last month", isUp: true }}
        />
        <KpiCard
          title="Avg Confidence"
          value="86.3%"
          icon={<Activity className="h-5 w-5" />}
          description="Across all predictions"
          trend={{ value: 3.2, label: "vs last month", isUp: true }}
        />
        <KpiCard
          title="Critical Components"
          value={12}
          icon={<AlertTriangle className="h-5 w-5" />}
          description="Require immediate attention"
          variant="danger"
          trend={{ value: 2, label: "vs last week", isUp: false }}
        />
        <KpiCard
          title="Models Available"
          value={8}
          icon={<Cpu className="h-5 w-5" />}
          description="Ensemble & standalone"
          trend={{ value: 0, label: "unchanged", isUp: true }}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="glass-card p-5">
          <div className="section-header">
            <h2 className="section-title">Prediction Input</h2>
            <Gauge className="h-5 w-5 text-muted-foreground" />
          </div>
          <div className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-muted-foreground">Tower ID</label>
              <input
                type="text"
                value={input.tower_id}
                onChange={(e) => setInput({ ...input, tower_id: e.target.value })}
                className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
                placeholder="Enter tower ID"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-muted-foreground">
                Health Score: <span className="text-foreground">{input.health_score ?? 50}</span>
              </label>
              <input
                type="range"
                min={0}
                max={100}
                value={input.health_score ?? 50}
                onChange={(e) => setInput({ ...input, health_score: Number(e.target.value) })}
                className="w-full accent-primary"
              />
              <div className="mt-1 flex justify-between text-xs text-muted-foreground">
                <span>0</span><span>50</span><span>100</span>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-muted-foreground">Days Since Inspection</label>
                <input
                  type="number"
                  min={0}
                  value={input.days_since_last_inspection}
                  onChange={(e) => setInput({ ...input, days_since_last_inspection: Number(e.target.value) })}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-muted-foreground">Overdue Maintenance</label>
                <input
                  type="number"
                  min={0}
                  value={input.overdue_maintenance_count}
                  onChange={(e) => setInput({ ...input, overdue_maintenance_count: Number(e.target.value) })}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-muted-foreground">Tower Age (years)</label>
                <input
                  type="number"
                  min={0}
                  max={50}
                  value={input.tower_age_years}
                  onChange={(e) => setInput({ ...input, tower_age_years: Number(e.target.value) })}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-muted-foreground">Weather Factor</label>
                <input
                  type="number"
                  min={0}
                  max={1}
                  step={0.1}
                  value={input.weather_deterioration_factor}
                  onChange={(e) => setInput({ ...input, weather_deterioration_factor: Number(e.target.value) })}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary"
                />
              </div>
            </div>
            <button
              onClick={handlePredict}
              disabled={predictAsset.isPending}
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground transition-all hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {predictAsset.isPending ? (
                <>
                  <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                  Running Prediction...
                </>
              ) : (
                <>
                  <Play className="h-4 w-4" />
                  Run Prediction
                </>
              )}
            </button>
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="section-header">
            <h2 className="section-title">Prediction Results</h2>
            <BarChart3 className="h-5 w-5 text-muted-foreground" />
          </div>
          {result ? (
            <div className="space-y-5 animate-fade-in">
              <div className="flex flex-col items-center gap-2">
                <HealthGauge
                  value={result.failure ? (1 - result.failure.probability) * 100 : 85}
                  label="Health Score"
                  size="md"
                />
                <div className="text-center">
                  <p className="text-sm text-muted-foreground">Failure Probability</p>
                  <p className="text-2xl font-bold">{(result.failure?.probability ?? 0) * 100 < 1 ? "<1" : ((result.failure?.probability ?? 0) * 100).toFixed(1)}%</p>
                </div>
              </div>

              <div>
                <div className="mb-1 flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">RUL Days</span>
                  <span className="text-sm font-semibold">{result.rul?.rul_days ?? "N/A"} days</span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
                  <div
                    className={`h-full rounded-full transition-all duration-1000 ${rulColor}`}
                    style={{ width: `${rulProgress}%` }}
                  />
                </div>
                <div className="mt-1 flex justify-between text-xs text-muted-foreground">
                  <span>0</span><span>730 days max</span>
                </div>
              </div>

              {result.failure && (
                <div>
                  <div className="mb-2 flex items-center gap-2">
                    <span className="text-sm text-muted-foreground">Severity:</span>
                    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${severityColor(result.failure.failure_severity)}`}>
                      {result.failure.failure_severity}
                    </span>
                  </div>
                  <div>
                    <span className="text-sm text-muted-foreground">Failure Category:</span>
                    <span className="ml-2 text-sm font-medium capitalize">{result.failure.failure_category.replace(/_/g, " ")}</span>
                  </div>
                </div>
              )}

              {result.failure?.contributing_factors && result.failure.contributing_factors.length > 0 && (
                <div>
                  <p className="mb-2 text-sm font-medium text-muted-foreground">Contributing Factors</p>
                  <div className="space-y-1">
                    {result.failure.contributing_factors.map((f, i) => (
                      <div key={i} className="flex items-center gap-2 rounded-lg bg-muted/50 px-3 py-1.5 text-sm">
                        <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-warning" />
                        <span>{f}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="rounded-lg border border-border bg-muted/20 p-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">Confidence Score</span>
                  <span className="text-lg font-bold text-primary">
                    {((result.failure?.confidence_score ?? 0) * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-primary transition-all duration-1000"
                    style={{ width: `${((result.failure?.confidence_score ?? 0) * 100)}%` }}
                  />
                </div>
              </div>

              {result.impact && (
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-border p-3">
                    <p className="text-xs text-muted-foreground">Est. Repair Cost</p>
                    <p className="text-lg font-bold">${result.impact.estimated_repair_cost.toLocaleString()}</p>
                  </div>
                  <div className="rounded-lg border border-border p-3">
                    <p className="text-xs text-muted-foreground">Est. Downtime</p>
                    <p className="text-lg font-bold">{result.impact.estimated_downtime_hours}h</p>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center py-12 text-center">
              <BarChart3 className="mb-3 h-12 w-12 text-muted-foreground/40" />
              <p className="text-sm text-muted-foreground">Run a prediction to see results</p>
              <p className="text-xs text-muted-foreground/60">Fill in the input form and click Run Prediction</p>
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="glass-card p-5">
          <div className="section-header">
            <h2 className="section-title">Predictor Selector</h2>
            <Brain className="h-5 w-5 text-muted-foreground" />
          </div>
          <p className="mb-4 text-xs text-muted-foreground">Select a prediction model for the analysis</p>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {PREDICTORS.map((p) => (
              <button
                key={p.id}
                onClick={() => setSelectedPredictor(p.id)}
                className={`rounded-lg border p-3 text-left transition-all ${
                  selectedPredictor === p.id
                    ? "border-primary bg-primary/5 ring-1 ring-primary"
                    : "border-border hover:border-primary/50 hover:bg-muted/30"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className={`text-sm font-semibold ${selectedPredictor === p.id ? "text-primary" : "text-foreground"}`}>
                    {p.name}
                  </span>
                  <span className="text-xs text-muted-foreground">{p.accuracy}%</span>
                </div>
                <p className="mt-0.5 text-xs text-muted-foreground">{p.description}</p>
              </button>
            ))}
          </div>
          {predictors && predictors.length > 0 && (
            <div className="mt-4 border-t border-border pt-3">
              <p className="text-xs text-muted-foreground">API-available predictors: {predictors.join(", ")}</p>
            </div>
          )}
        </div>

        <div className="glass-card p-5">
          <div className="section-header">
            <h2 className="section-title">Forecast Panel</h2>
            <TrendingUp className="h-5 w-5 text-muted-foreground" />
          </div>
          <p className="mb-4 text-xs text-muted-foreground">Predicted risk and health scores over time</p>
          <div className="space-y-4">
            {FORECAST_INTERVALS.map((interval, i) => {
              const riskForecast = result?.risk_forecasts?.[i];
              const healthForecast = result?.health_forecasts?.[i];
              const riskScore = riskForecast?.predicted_risk_score ?? Math.round(20 + Math.random() * 60);
              const healthScore = healthForecast?.predicted_health_score ?? Math.round(40 + Math.random() * 60);
              return (
                <div key={interval.days} className="rounded-lg border border-border p-3">
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-sm font-medium">{interval.label} Forecast</span>
                    <span className="text-xs text-muted-foreground">{interval.days} days ahead</span>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-muted-foreground">Risk Score</span>
                        <span className={`font-semibold ${
                          riskScore > 65 ? "text-red-500" : riskScore > 40 ? "text-yellow-500" : "text-green-500"
                        }`}>{riskScore}</span>
                      </div>
                      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-muted">
                        <div
                          className="h-full rounded-full bg-red-500 transition-all duration-700"
                          style={{ width: `${riskScore}%` }}
                        />
                      </div>
                    </div>
                    <div>
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-muted-foreground">Health Score</span>
                        <span className={`font-semibold ${
                          healthScore > 65 ? "text-green-500" : healthScore > 40 ? "text-yellow-500" : "text-red-500"
                        }`}>{healthScore}</span>
                      </div>
                      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-muted">
                        <div
                          className="h-full rounded-full bg-green-500 transition-all duration-700"
                          style={{ width: `${healthScore}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
