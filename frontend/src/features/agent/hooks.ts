import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { StartAgentRequest } from "@/types/agent";
import * as agentApi from "./api";

export const agentKeys = {
  all: ["agent"] as const,
  project: (projectId: string) => [...agentKeys.all, "project", projectId] as const,
  detail: (sessionId: string) => [...agentKeys.all, sessionId] as const,
};

export function useAgentRuns(projectId: string) {
  return useQuery({
    queryKey: agentKeys.project(projectId),
    queryFn: () => agentApi.listAgentRuns(projectId),
    enabled: !!projectId,
  });
}

export function useAgentRun(sessionId: string | null) {
  return useQuery({
    queryKey: agentKeys.detail(sessionId ?? ""),
    queryFn: () => agentApi.getAgentRun(sessionId!),
    enabled: !!sessionId,
  });
}

export function useStartAgentRun(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: StartAgentRequest) => agentApi.startAgentRun(projectId, payload),
    onSuccess: (data) => {
      queryClient.setQueryData(agentKeys.detail(data.id), data);
      void queryClient.invalidateQueries({ queryKey: agentKeys.project(projectId) });
    },
  });
}

export function useClearAgentMemory(projectId: string, sessionId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => agentApi.clearAgentMemory(sessionId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: agentKeys.detail(sessionId) });
      void queryClient.invalidateQueries({ queryKey: agentKeys.project(projectId) });
    },
  });
}
