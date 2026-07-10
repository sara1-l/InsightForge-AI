import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo } from "react";
import * as projectsApi from "./api";
import { getProjectListTotal, normalizeProjectListResponse } from "./utils";

export const projectKeys = {
  all: ["projects"] as const,
  list: () => [...projectKeys.all, "list"] as const,
  detail: (id: string) => [...projectKeys.all, "detail", id] as const,
};

export function useProjects() {
  return useQuery({
    queryKey: projectKeys.list(),
    queryFn: projectsApi.listProjects,
  });
}

/** Normalized project list — always exposes `items` as a safe array. */
export function useProjectItems() {
  const query = useProjects();
  const items = useMemo(
    () => normalizeProjectListResponse(query.data),
    [query.data]
  );
  const total = useMemo(
    () => getProjectListTotal(query.data, items),
    [query.data, items]
  );

  useEffect(() => {
    if (import.meta.env.DEV && query.data != null) {
      console.debug("[projects] API response shape:", query.data);
      console.debug("[projects] Normalized items count:", items.length);
    }
  }, [query.data, items.length]);

  return {
    ...query,
    items,
    total,
  };
}

export function useProject(id: string) {
  return useQuery({
    queryKey: projectKeys.detail(id),
    queryFn: () => projectsApi.getProject(id),
    enabled: !!id,
  });
}

export function useCreateProject() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: projectsApi.createProject,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: projectKeys.list() });
    },
  });
}

export function useDeleteProject() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: projectsApi.deleteProject,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: projectKeys.list() });
    },
  });
}
