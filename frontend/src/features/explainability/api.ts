import { apiClient } from "@/lib/api-client";
import type { AIResponseTrace, ExplainabilityOverview } from "@/types/explainability";

export async function getTrace(traceId: string): Promise<AIResponseTrace> {
  const response = await apiClient.get<AIResponseTrace>(`/api/v1/traces/${traceId}`);
  return response.data;
}

export async function getChatMessageTrace(messageId: string): Promise<AIResponseTrace> {
  const response = await apiClient.get<AIResponseTrace>(`/api/v1/chat/messages/${messageId}/trace`);
  return response.data;
}

export async function listProjectTraces(projectId: string, limit = 20): Promise<AIResponseTrace[]> {
  const response = await apiClient.get<AIResponseTrace[]>(`/api/v1/projects/${projectId}/traces`, {
    params: { limit },
  });
  return response.data;
}

export async function getProjectExplainabilityOverview(
  projectId: string
): Promise<ExplainabilityOverview> {
  const response = await apiClient.get<ExplainabilityOverview>(
    `/api/v1/projects/${projectId}/traces/overview`
  );
  return response.data;
}
