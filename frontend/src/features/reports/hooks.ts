import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { ExportFormat, GenerateReportRequest, WritingStyle, CitationStyle } from "@/types/reports";
import * as reportsApi from "./api";

export const reportKeys = {
  all: ["reports"] as const,
  project: (projectId: string) => [...reportKeys.all, "project", projectId] as const,
  detail: (reportId: string) => [...reportKeys.all, reportId] as const,
};

export function useProjectReports(projectId: string) {
  return useQuery({
    queryKey: reportKeys.project(projectId),
    queryFn: () => reportsApi.listProjectReports(projectId),
    enabled: !!projectId,
  });
}

export function useReport(reportId: string | null) {
  return useQuery({
    queryKey: reportKeys.detail(reportId ?? ""),
    queryFn: () => reportsApi.getReport(reportId!),
    enabled: !!reportId,
  });
}

export function useGenerateReport(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: GenerateReportRequest) =>
      reportsApi.generateReport(projectId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: reportKeys.project(projectId) });
    },
  });
}

export function useUpdateReport(reportId: string, projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: reportsApi.updateReportContent.bind(null, reportId),
    onSuccess: (data) => {
      queryClient.setQueryData(reportKeys.detail(reportId), data);
      queryClient.invalidateQueries({ queryKey: reportKeys.project(projectId) });
    },
  });
}

export function useRegenerateReport(reportId: string, projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      citation_style?: CitationStyle;
      writing_style?: WritingStyle;
      custom_instructions?: string;
    }) => reportsApi.regenerateReport(reportId, payload),
    onSuccess: (data) => {
      queryClient.setQueryData(reportKeys.detail(reportId), data);
      queryClient.invalidateQueries({ queryKey: reportKeys.project(projectId) });
    },
  });
}

export function useExportResearchReport(reportId: string) {
  return useMutation({
    mutationFn: (format: ExportFormat) => reportsApi.exportResearchReport(reportId, format),
  });
}
