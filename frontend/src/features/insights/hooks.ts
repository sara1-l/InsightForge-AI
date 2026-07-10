import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { InsightAction, KnowledgeStatus } from "@/types/knowledge";
import * as insightsApi from "./api";

const ACTIVE_STATUSES: KnowledgeStatus[] = ["pending", "processing"];

export const insightKeys = {
  all: ["insights"] as const,
  detail: (projectId: string, documentId: string) =>
    [...insightKeys.all, projectId, documentId] as const,
};

export function useDocumentInsights(
  projectId: string,
  documentId: string,
  enabled: boolean
) {
  return useQuery({
    queryKey: insightKeys.detail(projectId, documentId),
    queryFn: () => insightsApi.getDocumentInsights(projectId, documentId),
    enabled: enabled && !!projectId && !!documentId,
    retry: (failureCount, error) => {
      const status = (error as { response?: { status?: number } })?.response?.status;
      if (status === 404) return failureCount < 8;
      return failureCount < 2;
    },
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status && ACTIVE_STATUSES.includes(status) ? 2000 : false;
    },
  });
}

export function useRegenerateInsights(projectId: string, documentId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => insightsApi.regenerateDocumentInsights(projectId, documentId),
    onSuccess: (data) => {
      queryClient.setQueryData(insightKeys.detail(projectId, documentId), data);
    },
  });
}

export function useInsightAction(projectId: string, documentId: string) {
  return useMutation({
    mutationFn: (action: InsightAction) =>
      insightsApi.runInsightAction(projectId, documentId, action),
  });
}
