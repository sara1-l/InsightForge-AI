import { apiClient } from "@/lib/api-client";
import type {
  AgentRunDebug,
  DebugSessionSummary,
  ProjectDebugOverview,
  TraceDebug,
} from "@/types/debug";
import type { DebugError } from "@/types/debug";

export async function getTraceDebug(traceId: string): Promise<TraceDebug> {
  const response = await apiClient.get<TraceDebug>(`/api/v1/debug/traces/${traceId}`);
  return response.data;
}

export async function getMessageDebug(messageId: string): Promise<TraceDebug> {
  const response = await apiClient.get<TraceDebug>(`/api/v1/debug/messages/${messageId}`);
  return response.data;
}

export async function getAgentRunDebug(sessionId: string): Promise<AgentRunDebug> {
  const response = await apiClient.get<AgentRunDebug>(`/api/v1/debug/agent/runs/${sessionId}`);
  return response.data;
}

export async function getProjectDebugOverview(projectId: string): Promise<ProjectDebugOverview> {
  const response = await apiClient.get<ProjectDebugOverview>(
    `/api/v1/debug/projects/${projectId}/overview`
  );
  return response.data;
}

export async function listProjectDebugSessions(projectId: string): Promise<DebugSessionSummary[]> {
  const response = await apiClient.get<DebugSessionSummary[]>(
    `/api/v1/debug/projects/${projectId}/sessions`
  );
  return response.data;
}

export async function listProjectDebugErrors(projectId: string): Promise<DebugError[]> {
  const response = await apiClient.get<DebugError[]>(`/api/v1/debug/projects/${projectId}/errors`);
  return response.data;
}

export async function exportTraceDebug(traceId: string, format: "csv" | "json" | "pdf"): Promise<Blob> {
  const response = await apiClient.get(`/api/v1/debug/traces/${traceId}/export`, {
    params: { format },
    responseType: "blob",
  });
  return response.data;
}
