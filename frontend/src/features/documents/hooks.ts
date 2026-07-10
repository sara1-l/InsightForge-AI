import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { DocumentStatus } from "@/types/document";
import * as documentsApi from "./api";

export const documentKeys = {
  all: ["documents"] as const,
  list: (projectId: string) => [...documentKeys.all, "list", projectId] as const,
  detail: (projectId: string, documentId: string) =>
    [...documentKeys.all, "detail", projectId, documentId] as const,
  text: (projectId: string, documentId: string) =>
    [...documentKeys.all, "text", projectId, documentId] as const,
  tables: (projectId: string, documentId: string) =>
    [...documentKeys.all, "tables", projectId, documentId] as const,
  metadata: (projectId: string, documentId: string) =>
    [...documentKeys.all, "metadata", projectId, documentId] as const,
  status: (projectId: string, documentId: string) =>
    [...documentKeys.all, "status", projectId, documentId] as const,
  logs: (projectId: string, documentId: string) =>
    [...documentKeys.all, "logs", projectId, documentId] as const,
};

const ACTIVE_STATUSES: DocumentStatus[] = ["pending", "processing"];

export function useDocuments(projectId: string) {
  return useQuery({
    queryKey: documentKeys.list(projectId),
    queryFn: () => documentsApi.listDocuments(projectId),
    enabled: !!projectId,
    refetchInterval: (query) => {
      const hasActive = query.state.data?.items.some((doc) =>
        ACTIVE_STATUSES.includes(doc.status)
      );
      return hasActive ? 2000 : false;
    },
  });
}

export function useDocument(projectId: string, documentId: string) {
  return useQuery({
    queryKey: documentKeys.detail(projectId, documentId),
    queryFn: () => documentsApi.getDocument(projectId, documentId),
    enabled: !!projectId && !!documentId,
  });
}

export function useDocumentText(projectId: string, documentId: string, enabled: boolean) {
  return useQuery({
    queryKey: documentKeys.text(projectId, documentId),
    queryFn: () => documentsApi.getDocumentText(projectId, documentId),
    enabled: enabled && !!projectId && !!documentId,
  });
}

export function useDocumentTables(projectId: string, documentId: string, enabled: boolean) {
  return useQuery({
    queryKey: documentKeys.tables(projectId, documentId),
    queryFn: () => documentsApi.getDocumentTables(projectId, documentId),
    enabled: enabled && !!projectId && !!documentId,
  });
}

export function useDocumentMetadata(projectId: string, documentId: string, enabled: boolean) {
  return useQuery({
    queryKey: documentKeys.metadata(projectId, documentId),
    queryFn: () => documentsApi.getDocumentMetadata(projectId, documentId),
    enabled: enabled && !!projectId && !!documentId,
  });
}

export function useProcessingStatus(projectId: string, documentId: string) {
  return useQuery({
    queryKey: documentKeys.status(projectId, documentId),
    queryFn: () => documentsApi.getProcessingStatus(projectId, documentId),
    enabled: !!projectId && !!documentId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status && ACTIVE_STATUSES.includes(status) ? 2000 : false;
    },
  });
}

export function useProcessingLogs(projectId: string, documentId: string, poll = false) {
  return useQuery({
    queryKey: documentKeys.logs(projectId, documentId),
    queryFn: () => documentsApi.getProcessingLogs(projectId, documentId),
    enabled: !!projectId && !!documentId,
    refetchInterval: poll ? 2000 : false,
  });
}

export function useUploadDocument(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ file, title }: { file: File; title?: string }) =>
      documentsApi.uploadDocument(projectId, file, title),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: documentKeys.list(projectId) });
    },
  });
}

export function useDeleteDocument(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (documentId: string) => documentsApi.deleteDocument(projectId, documentId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: documentKeys.list(projectId) });
    },
  });
}
