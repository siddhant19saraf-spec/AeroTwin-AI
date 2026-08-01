import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";
import type { Tower, PaginatedResponse } from "@/types";

interface TowerFilters {
  page?: number;
  size?: number;
  status?: string;
  region?: string;
  type?: string;
  search?: string;
}

export function useTowers(filters?: TowerFilters) {
  return useQuery({
    queryKey: ["towers", filters],
    queryFn: async (): Promise<PaginatedResponse<Tower>> => {
      const params = new URLSearchParams();
      if (filters?.page) params.set("page", String(filters.page));
      if (filters?.size) params.set("size", String(filters.size));
      if (filters?.status) params.set("status", filters.status);
      if (filters?.region) params.set("region", filters.region);
      if (filters?.type) params.set("type", filters.type);
      if (filters?.search) params.set("search", filters.search);
      const { data } = await apiClient.get(`/towers?${params}`);
      return { items: data.items ?? data, total: data.total ?? data.length, page: filters?.page ?? 1, size: filters?.size ?? 10, pages: Math.ceil((data.total ?? data.length) / (filters?.size ?? 10)) };
    },
    staleTime: 30000,
  });
}

export function useTower(id: string) {
  return useQuery({
    queryKey: ["tower", id],
    queryFn: async (): Promise<Tower> => {
      const { data } = await apiClient.get(`/towers/${id}`);
      return data;
    },
    enabled: !!id,
    staleTime: 30000,
  });
}

export function useCreateTower() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (tower: Partial<Tower>): Promise<Tower> => {
      const { data } = await apiClient.post("/towers", tower);
      return data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["towers"] });
    },
  });
}

export function useUpdateTower() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, ...tower }: Partial<Tower> & { id: string }): Promise<Tower> => {
      const { data } = await apiClient.put(`/towers/${id}`, tower);
      return data;
    },
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ["towers"] });
      queryClient.invalidateQueries({ queryKey: ["tower", variables.id] });
    },
  });
}

export function useDeleteTower() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: string): Promise<void> => {
      await apiClient.delete(`/towers/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["towers"] });
    },
  });
}
