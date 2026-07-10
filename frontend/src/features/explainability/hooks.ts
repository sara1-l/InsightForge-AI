import { useQuery } from "@tanstack/react-query";
import * as explainabilityApi from "./api";

export const explainabilityKeys = {
  all: ["explainability"] as const,
  trace: (traceId: string) => [...explainabilityKeys.all, "trace", traceId] as const,
  messageTrace: (messageId: string) =>
    [...explainabilityKeys.all, "message-trace", messageId] as const,
  projectTraces: (projectId: string, limit: number) =>
    [...explainabilityKeys.all, "project-traces", projectId, limit] as const,
  projectOverview: (projectId: string) =>
    [...explainabilityKeys.all, "project-overview", projectId] as const,
};

export function useTrace(traceId: string | null) {
  return useQuery({
    queryKey: explainabilityKeys.trace(traceId ?? ""),
    queryFn: () => explainabilityApi.getTrace(traceId!),
    enabled: !!traceId,
    staleTime: 60_000,
  });
}

export function useChatMessageTrace(messageId: string | null, enabled = true) {
  return useQuery({
    queryKey: explainabilityKeys.messageTrace(messageId ?? ""),
    queryFn: () => explainabilityApi.getChatMessageTrace(messageId!),
    enabled: enabled && !!messageId,
    staleTime: 60_000,
    retry: false,
  });
}

export function useProjectTraces(projectId: string, limit = 20) {
  return useQuery({
    queryKey: explainabilityKeys.projectTraces(projectId, limit),
    queryFn: () => explainabilityApi.listProjectTraces(projectId, limit),
    enabled: !!projectId,
    staleTime: 30_000,
  });
}

export function useProjectExplainabilityOverview(projectId: string) {
  return useQuery({
    queryKey: explainabilityKeys.projectOverview(projectId),
    queryFn: () => explainabilityApi.getProjectExplainabilityOverview(projectId),
    enabled: !!projectId,
    staleTime: 30_000,
  });
}
