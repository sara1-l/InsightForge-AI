import { apiClient } from "@/lib/api-client";
import type {
  ChatHistory,
  ChatRequestPayload,
  ChatResponse,
  ChatSessionSummary,
  DocumentChatRequestPayload,
} from "@/types/chat";

export async function chatWithProject(
  projectId: string,
  payload: ChatRequestPayload
): Promise<ChatResponse> {
  const response = await apiClient.post<ChatResponse>(
    `/api/v1/chat/project/${projectId}`,
    payload
  );
  return response.data;
}

export async function chatWithDocument(
  documentId: string,
  payload: DocumentChatRequestPayload
): Promise<ChatResponse> {
  const response = await apiClient.post<ChatResponse>(
    `/api/v1/chat/document/${documentId}`,
    payload
  );
  return response.data;
}

export async function getChatHistory(sessionId: string): Promise<ChatHistory> {
  const response = await apiClient.get<ChatHistory>("/api/v1/chat/history", {
    params: { session_id: sessionId },
  });
  return response.data;
}

export async function listChatSessions(
  projectId: string,
  documentId?: string
): Promise<ChatSessionSummary[]> {
  const response = await apiClient.get<ChatSessionSummary[]>("/api/v1/chat/sessions", {
    params: { project_id: projectId, document_id: documentId },
  });
  return response.data;
}
