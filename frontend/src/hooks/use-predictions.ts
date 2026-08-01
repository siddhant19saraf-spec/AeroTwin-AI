import { useQuery, useMutation } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";
import type {
  ComponentPrediction,
  FleetPredictionResult,
  RULPrediction,
  MaintenanceRecommendation,
  BusinessImpact,
  RiskForecast,
  HealthForecast,
  PredictionHistoryResponse,
  PredictionInput,
} from "@/types";

export function usePredictAsset() {
  return useMutation({
    mutationFn: async (input: PredictionInput): Promise<ComponentPrediction> => {
      const { data } = await apiClient.post("/predict/asset", input);
      return data;
    },
  });
}

export function usePredictFleet() {
  return useMutation({
    mutationFn: async (inputs: PredictionInput[]): Promise<FleetPredictionResult> => {
      const { data } = await apiClient.post("/predict/fleet", inputs);
      return data;
    },
  });
}

export function usePredictRUL() {
  return useMutation({
    mutationFn: async ({
      input,
      component,
    }: {
      input: PredictionInput;
      component: string;
    }): Promise<RULPrediction> => {
      const { data } = await apiClient.post(`/predict/rul?component=${component}`, input);
      return data;
    },
  });
}

export function usePredictRecommendations() {
  return useMutation({
    mutationFn: async ({
      input,
      component,
    }: {
      input: PredictionInput;
      component: string;
    }): Promise<MaintenanceRecommendation> => {
      const { data } = await apiClient.post(`/predict/recommendations?component=${component}`, input);
      return data;
    },
  });
}

export function usePredictImpact() {
  return useMutation({
    mutationFn: async ({
      input,
      component,
    }: {
      input: PredictionInput;
      component: string;
    }): Promise<BusinessImpact> => {
      const { data } = await apiClient.post(`/predict/impact?component=${component}`, input);
      return data;
    },
  });
}

export function usePredictForecasts() {
  return useMutation({
    mutationFn: async (input: PredictionInput): Promise<{
      risk_forecasts: RiskForecast[];
      health_forecasts: HealthForecast[];
    }> => {
      const { data } = await apiClient.post("/predict/forecast", input);
      return data;
    },
  });
}

export function usePredictConfig() {
  return useQuery({
    queryKey: ["predict-config"],
    queryFn: async () => {
      const { data } = await apiClient.get("/predict/config");
      return data;
    },
    staleTime: 300000,
  });
}

export function usePredictors() {
  return useQuery({
    queryKey: ["predictors"],
    queryFn: async (): Promise<string[]> => {
      const { data } = await apiClient.get("/predict/predictors");
      return data;
    },
    staleTime: 300000,
  });
}

export function usePredictionHistory(towerId?: string, page = 1, size = 20) {
  return useQuery({
    queryKey: ["prediction-history", towerId, page],
    queryFn: async (): Promise<PredictionHistoryResponse> => {
      const params = new URLSearchParams({ page: String(page), size: String(size) });
      if (towerId) params.set("tower_id", towerId);
      const { data } = await apiClient.get(`/predict/history?${params}`);
      return data;
    },
    staleTime: 60000,
  });
}
