import { apiClient } from "@/lib/api-client";
import type {
  AnalyticsOverview,
  DocumentAnalyticsResponse,
  ModelAnalytics,
  ProjectAnalytics,
  TimelineAnalytics,
  UserAnalytics,
} from "@/types/analytics";

export async function getAnalyticsOverview(projectId: string): Promise<AnalyticsOverview> {
  const response = await apiClient.get<AnalyticsOverview>("/api/v1/analytics/overview", {
    params: { project_id: projectId },
  });
  return response.data;
}

export async function getProjectAnalytics(projectId: string): Promise<ProjectAnalytics> {
  const response = await apiClient.get<ProjectAnalytics>(`/api/v1/analytics/project/${projectId}`);
  return response.data;
}

export async function getDocumentAnalytics(projectId: string): Promise<DocumentAnalyticsResponse> {
  const response = await apiClient.get<DocumentAnalyticsResponse>(
    `/api/v1/analytics/document/${projectId}`
  );
  return response.data;
}

export async function getUserAnalytics(projectId: string): Promise<UserAnalytics> {
  const response = await apiClient.get<UserAnalytics>("/api/v1/analytics/user", {
    params: { project_id: projectId },
  });
  return response.data;
}

export async function getModelAnalytics(projectId: string): Promise<ModelAnalytics> {
  const response = await apiClient.get<ModelAnalytics>("/api/v1/analytics/model", {
    params: { project_id: projectId },
  });
  return response.data;
}

export async function getTimelineAnalytics(projectId: string): Promise<TimelineAnalytics> {
  const response = await apiClient.get<TimelineAnalytics>("/api/v1/analytics/timeline", {
    params: { project_id: projectId, limit: 100 },
  });
  return response.data;
}

export async function exportProjectAnalytics(
  projectId: string,
  format: "csv" | "json" | "pdf"
): Promise<Blob> {
  const response = await apiClient.get(`/api/v1/analytics/project/${projectId}/export`, {
    params: { format },
    responseType: "blob",
  });
  return response.data;
}
