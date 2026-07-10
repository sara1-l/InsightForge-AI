import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { IntelligenceStatus } from "@/types/intelligence";
import * as intelligenceApi from "./api";

const ACTIVE: IntelligenceStatus[] = ["pending", "processing"];

export const intelligenceKeys = {
  all: ["intelligence"] as const,
  detail: (projectId: string) => [...intelligenceKeys.all, projectId] as const,
};

export function useProjectIntelligence(projectId: string, enabled = true) {
  return useQuery({
    queryKey: intelligenceKeys.detail(projectId),
    queryFn: () => intelligenceApi.getProjectIntelligence(projectId),
    enabled: enabled && !!projectId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status && ACTIVE.includes(status) ? 3000 : false;
    },
  });
}

export function useAnalyzeProject(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (force: boolean = true) => intelligenceApi.analyzeProject(projectId, force),
    onSuccess: (data) => {
      queryClient.setQueryData(intelligenceKeys.detail(projectId), data);
    },
  });
}

export function useCompareDocuments(projectId: string) {
  return useMutation({
    mutationFn: (documentIds: string[]) =>
      intelligenceApi.compareDocuments(projectId, documentIds),
  });
}

export function useExportReport(projectId: string) {
  return useMutation({
    mutationFn: (format: "pdf" | "docx") => intelligenceApi.exportReport(projectId, format),
  });
}
