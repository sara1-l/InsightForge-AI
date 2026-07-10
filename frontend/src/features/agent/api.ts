import { apiClient } from "@/lib/api-client";
import type {
  AgentSession,
  AgentSessionDetail,
  AgentSessionListItem,
  StartAgentRequest,
} from "@/types/agent";

export async function startAgentRun(
  projectId: string,
  payload: StartAgentRequest
): Promise<AgentSessionDetail> {
  const response = await apiClient.post<AgentSessionDetail>(
    `/api/v1/projects/${projectId}/agent/runs`,
    payload
  );
  return response.data;
}

export async function listAgentRuns(
  projectId: string
): Promise<{ items: AgentSessionListItem[]; total: number }> {
  const response = await apiClient.get<{ items: AgentSessionListItem[]; total: number }>(
    `/api/v1/projects/${projectId}/agent/runs`
  );
  return response.data;
}

export async function getAgentRun(sessionId: string): Promise<AgentSessionDetail> {
  const response = await apiClient.get<AgentSessionDetail>(`/api/v1/agent/runs/${sessionId}`);
  return response.data;
}

export async function clearAgentMemory(sessionId: string): Promise<AgentSession> {
  const response = await apiClient.post<AgentSession>(
    `/api/v1/agent/runs/${sessionId}/clear-memory`
  );
  return response.data;
}
