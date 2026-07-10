import { apiClient } from "@/lib/api-client";
import type {
  DocumentChunksDebug,
  ProjectChunksOverview,
  ProjectRetrievalStats,
  RetrievalInspectRequest,
  RetrievalInspectResponse,
  SemanticSearchRequest,
  SemanticSearchResponse,
} from "@/types/search";

export async function semanticSearch(
  payload: SemanticSearchRequest
): Promise<SemanticSearchResponse> {
  const response = await apiClient.post<SemanticSearchResponse>(
    "/api/v1/search/semantic",
    payload
  );
  return response.data;
}

export async function getProjectRetrievalStats(
  projectId: string
): Promise<ProjectRetrievalStats> {
  const response = await apiClient.get<ProjectRetrievalStats>(
    `/api/v1/projects/${projectId}/retrieval/stats`
  );
  return response.data;
}

export async function getProjectChunksOverview(
  projectId: string
): Promise<ProjectChunksOverview> {
  const response = await apiClient.get<ProjectChunksOverview>(
    `/api/v1/projects/${projectId}/retrieval/chunks`
  );
  return response.data;
}

export async function getDocumentChunks(
  projectId: string,
  documentId: string
): Promise<DocumentChunksDebug> {
  const response = await apiClient.get<DocumentChunksDebug>(
    `/api/v1/projects/${projectId}/documents/${documentId}/chunks`
  );
  return response.data;
}

export async function reindexDocument(
  projectId: string,
  documentId: string
): Promise<{ message: string; chunk_count: number }> {
  const response = await apiClient.post<{ message: string; chunk_count: number }>(
    `/api/v1/projects/${projectId}/documents/${documentId}/reindex`
  );
  return response.data;
}

export async function inspectRetrieval(
  projectId: string,
  payload: RetrievalInspectRequest
): Promise<RetrievalInspectResponse> {
  const response = await apiClient.post<RetrievalInspectResponse>(
    `/api/v1/projects/${projectId}/retrieval/inspect`,
    payload
  );
  return response.data;
}
