import { useMutation, useQuery } from "@tanstack/react-query";
import * as analyticsApi from "./api";

export const analyticsKeys = {
  all: ["analytics"] as const,
  overview: (projectId: string) => [...analyticsKeys.all, "overview", projectId] as const,
  project: (projectId: string) => [...analyticsKeys.all, "project", projectId] as const,
  documents: (projectId: string) => [...analyticsKeys.all, "documents", projectId] as const,
  user: (projectId: string) => [...analyticsKeys.all, "user", projectId] as const,
  model: (projectId: string) => [...analyticsKeys.all, "model", projectId] as const,
  timeline: (projectId: string) => [...analyticsKeys.all, "timeline", projectId] as const,
};

export function useAnalyticsOverview(projectId: string) {
  return useQuery({
    queryKey: analyticsKeys.overview(projectId),
    queryFn: () => analyticsApi.getAnalyticsOverview(projectId),
    enabled: !!projectId,
    staleTime: 30_000,
  });
}

export function useProjectAnalytics(projectId: string) {
  return useQuery({
    queryKey: analyticsKeys.project(projectId),
    queryFn: () => analyticsApi.getProjectAnalytics(projectId),
    enabled: !!projectId,
    staleTime: 30_000,
  });
}

export function useDocumentAnalytics(projectId: string) {
  return useQuery({
    queryKey: analyticsKeys.documents(projectId),
    queryFn: () => analyticsApi.getDocumentAnalytics(projectId),
    enabled: !!projectId,
    staleTime: 30_000,
  });
}

export function useUserAnalytics(projectId: string) {
  return useQuery({
    queryKey: analyticsKeys.user(projectId),
    queryFn: () => analyticsApi.getUserAnalytics(projectId),
    enabled: !!projectId,
    staleTime: 30_000,
  });
}

export function useModelAnalytics(projectId: string) {
  return useQuery({
    queryKey: analyticsKeys.model(projectId),
    queryFn: () => analyticsApi.getModelAnalytics(projectId),
    enabled: !!projectId,
    staleTime: 30_000,
  });
}

export function useTimelineAnalytics(projectId: string) {
  return useQuery({
    queryKey: analyticsKeys.timeline(projectId),
    queryFn: () => analyticsApi.getTimelineAnalytics(projectId),
    enabled: !!projectId,
    staleTime: 30_000,
  });
}

export function useExportProjectAnalytics(projectId: string) {
  return useMutation({
    mutationFn: (format: "csv" | "json" | "pdf") =>
      analyticsApi.exportProjectAnalytics(projectId, format),
  });
}
