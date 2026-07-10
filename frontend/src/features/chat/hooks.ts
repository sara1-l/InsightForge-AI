import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as chatApi from "./api";
import type { ChatAction, ChatRequestPayload } from "@/types/chat";

export function useChatHistory(sessionId: string | null) {
  return useQuery({
    queryKey: ["chat-history", sessionId],
    queryFn: () => chatApi.getChatHistory(sessionId!),
    enabled: !!sessionId,
  });
}

export function useChatSessions(projectId: string, documentId?: string) {
  return useQuery({
    queryKey: ["chat-sessions", projectId, documentId],
    queryFn: () => chatApi.listChatSessions(projectId, documentId),
    enabled: !!projectId,
  });
}

export function useProjectChat(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ChatRequestPayload) => chatApi.chatWithProject(projectId, payload),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["chat-history", data.session_id] });
      queryClient.invalidateQueries({ queryKey: ["chat-sessions", projectId] });
    },
  });
}

export function useDocumentChat(projectId: string, documentId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { message: string; session_id?: string; action?: ChatAction }) =>
      chatApi.chatWithDocument(documentId, { ...payload, project_id: projectId }),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["chat-history", data.session_id] });
      queryClient.invalidateQueries({ queryKey: ["chat-sessions", projectId, documentId] });
    },
  });
}
