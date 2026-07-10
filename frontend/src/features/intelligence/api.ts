import { apiClient } from "@/lib/api-client";
import type {
  ComparisonResult,
  ProjectIntelligence,
  ProjectIntelligenceSnapshot,
} from "@/types/intelligence";

export async function getProjectIntelligence(projectId: string): Promise<ProjectIntelligence> {
  const response = await apiClient.get<ProjectIntelligence>(
    `/api/v1/projects/${projectId}/intelligence`
  );
  return response.data;
}

export async function analyzeProject(
  projectId: string,
  force = false
): Promise<ProjectIntelligence> {
  const response = await apiClient.post<ProjectIntelligence>(
    `/api/v1/projects/${projectId}/intelligence/analyze`,
    { force }
  );
  return response.data;
}

export async function compareDocuments(
  projectId: string,
  documentIds: string[]
): Promise<ComparisonResult> {
  const response = await apiClient.post<ComparisonResult>(
    `/api/v1/projects/${projectId}/intelligence/compare`,
    { document_ids: documentIds }
  );
  return response.data;
}

export async function exportReport(
  projectId: string,
  format: "pdf" | "docx"
): Promise<Blob> {
  const response = await apiClient.get(
    `/api/v1/projects/${projectId}/intelligence/export?format=${format}`,
    { responseType: "blob" }
  );
  return response.data;
}

export async function getIntelligenceSnapshot(
  projectId: string
): Promise<ProjectIntelligenceSnapshot> {
  const response = await apiClient.get<ProjectIntelligenceSnapshot>(
    `/api/v1/projects/${projectId}/intelligence/snapshot`
  );
  return response.data;
}
