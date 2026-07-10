import { useMutation, useQuery } from "@tanstack/react-query";
import type { RetrievalInspectRequest } from "@/types/search";
import * as searchApi from "./api";

export function useSemanticSearch() {
  return useMutation({
    mutationFn: searchApi.semanticSearch,
  });
}

export function useProjectRetrievalStats(projectId: string) {
  return useQuery({
    queryKey: ["retrieval-stats", projectId],
    queryFn: () => searchApi.getProjectRetrievalStats(projectId),
    enabled: !!projectId,
  });
}

export function useProjectChunksOverview(projectId: string) {
  return useQuery({
    queryKey: ["retrieval-chunks", projectId],
    queryFn: () => searchApi.getProjectChunksOverview(projectId),
    enabled: !!projectId,
  });
}

export function useDocumentChunks(projectId: string, documentId: string | null) {
  return useQuery({
    queryKey: ["document-chunks", projectId, documentId],
    queryFn: () => searchApi.getDocumentChunks(projectId, documentId!),
    enabled: !!projectId && !!documentId,
  });
}

export function useReindexDocument(projectId: string) {
  return useMutation({
    mutationFn: (documentId: string) => searchApi.reindexDocument(projectId, documentId),
  });
}

export function useRetrievalInspect(projectId: string) {
  return useMutation({
    mutationFn: (payload: RetrievalInspectRequest) =>
      searchApi.inspectRetrieval(projectId, payload),
  });
}
