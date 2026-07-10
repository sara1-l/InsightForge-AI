import { useMutation, useQuery } from "@tanstack/react-query";
import * as debugApi from "./api";

export const debugKeys = {
  all: ["debug"] as const,
  trace: (traceId: string) => [...debugKeys.all, "trace", traceId] as const,
  message: (messageId: string) => [...debugKeys.all, "message", messageId] as const,
  agent: (sessionId: string) => [...debugKeys.all, "agent", sessionId] as const,
  overview: (projectId: string) => [...debugKeys.all, "overview", projectId] as const,
  sessions: (projectId: string) => [...debugKeys.all, "sessions", projectId] as const,
  errors: (projectId: string) => [...debugKeys.all, "errors", projectId] as const,
};

export function useTraceDebug(traceId: string | null) {
  return useQuery({
    queryKey: debugKeys.trace(traceId ?? ""),
    queryFn: () => debugApi.getTraceDebug(traceId!),
    enabled: !!traceId,
  });
}

export function useMessageDebug(messageId: string | null) {
  return useQuery({
    queryKey: debugKeys.message(messageId ?? ""),
    queryFn: () => debugApi.getMessageDebug(messageId!),
    enabled: !!messageId,
  });
}

export function useAgentRunDebug(sessionId: string | null) {
  return useQuery({
    queryKey: debugKeys.agent(sessionId ?? ""),
    queryFn: () => debugApi.getAgentRunDebug(sessionId!),
    enabled: !!sessionId,
  });
}

export function useProjectDebugOverview(projectId: string) {
  return useQuery({
    queryKey: debugKeys.overview(projectId),
    queryFn: () => debugApi.getProjectDebugOverview(projectId),
    enabled: !!projectId,
    staleTime: 15_000,
  });
}

export function useProjectDebugSessions(projectId: string) {
  return useQuery({
    queryKey: debugKeys.sessions(projectId),
    queryFn: () => debugApi.listProjectDebugSessions(projectId),
    enabled: !!projectId,
    staleTime: 15_000,
  });
}

export function useProjectDebugErrors(projectId: string) {
  return useQuery({
    queryKey: debugKeys.errors(projectId),
    queryFn: () => debugApi.listProjectDebugErrors(projectId),
    enabled: !!projectId,
    staleTime: 15_000,
  });
}

export function useExportTraceDebug() {
  return useMutation({
    mutationFn: ({ traceId, format }: { traceId: string; format: "csv" | "json" | "pdf" }) =>
      debugApi.exportTraceDebug(traceId, format),
  });
}
