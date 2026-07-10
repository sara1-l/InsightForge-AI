import { apiClient } from "@/lib/api-client";
import type {
  GenerateReportRequest,
  ReportSection,
  ResearchReport,
  ResearchReportListItem,
  ReportVersion,
  WritingStyle,
  CitationStyle,
  ExportFormat,
} from "@/types/reports";

export async function generateReport(
  projectId: string,
  payload: GenerateReportRequest
): Promise<ResearchReport> {
  const response = await apiClient.post<ResearchReport>(
    `/api/v1/projects/${projectId}/reports/generate`,
    payload
  );
  return response.data;
}

export async function listProjectReports(
  projectId: string
): Promise<{ items: ResearchReportListItem[]; total: number }> {
  const response = await apiClient.get<{ items: ResearchReportListItem[]; total: number }>(
    `/api/v1/projects/${projectId}/reports`
  );
  return response.data;
}

export async function getReport(reportId: string): Promise<ResearchReport> {
  const response = await apiClient.get<ResearchReport>(`/api/v1/reports/${reportId}`);
  return response.data;
}

export async function updateReportContent(
  reportId: string,
  payload: {
    title?: string;
    abstract?: string;
    sections?: ReportSection[];
  }
): Promise<ResearchReport> {
  const response = await apiClient.patch<ResearchReport>(
    `/api/v1/reports/${reportId}`,
    payload
  );
  return response.data;
}

export async function regenerateReport(
  reportId: string,
  payload: {
    citation_style?: CitationStyle;
    writing_style?: WritingStyle;
    custom_instructions?: string;
  }
): Promise<ResearchReport> {
  const response = await apiClient.post<ResearchReport>(
    `/api/v1/reports/${reportId}/regenerate`,
    payload
  );
  return response.data;
}

export async function listReportVersions(reportId: string): Promise<ReportVersion[]> {
  const response = await apiClient.get<ReportVersion[]>(
    `/api/v1/reports/${reportId}/versions`
  );
  return response.data;
}

export async function exportResearchReport(
  reportId: string,
  format: ExportFormat
): Promise<Blob> {
  const response = await apiClient.get(`/api/v1/reports/${reportId}/export`, {
    params: { format },
    responseType: "blob",
  });
  return response.data;
}
