import { apiClient } from "@/lib/api-client";
import type {
  DocumentKnowledge,
  InsightAction,
  InsightActionResponse,
} from "@/types/knowledge";

export async function getDocumentInsights(
  projectId: string,
  documentId: string
): Promise<DocumentKnowledge> {
  const response = await apiClient.get<DocumentKnowledge>(
    `/api/v1/projects/${projectId}/documents/${documentId}/insights`
  );
  return response.data;
}

export async function regenerateDocumentInsights(
  projectId: string,
  documentId: string
): Promise<DocumentKnowledge> {
  const response = await apiClient.post<DocumentKnowledge>(
    `/api/v1/projects/${projectId}/documents/${documentId}/insights/regenerate`
  );
  return response.data;
}

export async function runInsightAction(
  projectId: string,
  documentId: string,
  action: InsightAction
): Promise<InsightActionResponse> {
  const response = await apiClient.post<InsightActionResponse>(
    `/api/v1/projects/${projectId}/documents/${documentId}/insights/action`,
    { action }
  );
  return response.data;
}
