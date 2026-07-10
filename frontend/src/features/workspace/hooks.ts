import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as workspaceApi from "./api";

export const workspaceKeys = {
  all: ["workspace"] as const,
  dashboard: (projectId: string) => [...workspaceKeys.all, "dashboard", projectId] as const,
  notes: (params: Record<string, string | undefined>) => [...workspaceKeys.all, "notes", params] as const,
  bookmarks: (projectId?: string) => [...workspaceKeys.all, "bookmarks", projectId] as const,
  favorites: () => [...workspaceKeys.all, "favorites"] as const,
  tags: (query?: string) => [...workspaceKeys.all, "tags", query] as const,
  tagAssignments: (params: Record<string, string | undefined>) =>
    [...workspaceKeys.all, "tagAssignments", params] as const,
  readingStatus: (documentId: string) => [...workspaceKeys.all, "readingStatus", documentId] as const,
  activity: (projectId: string) => [...workspaceKeys.all, "activity", projectId] as const,
  globalSearch: (query: string) => [...workspaceKeys.all, "globalSearch", query] as const,
};

export function useProjectDashboard(projectId: string) {
  return useQuery({
    queryKey: workspaceKeys.dashboard(projectId),
    queryFn: () => workspaceApi.getProjectDashboard(projectId),
    enabled: !!projectId,
  });
}

export function useNotes(params: { project_id?: string; document_id?: string; chat_message_id?: string }) {
  return useQuery({
    queryKey: workspaceKeys.notes(params),
    queryFn: () => workspaceApi.listNotes(params),
  });
}

export function useCreateNote() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: workspaceApi.createNote,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: workspaceKeys.all });
    },
  });
}

export function useUpdateNote() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ noteId, payload }: { noteId: string; payload: { title?: string; content?: string } }) =>
      workspaceApi.updateNote(noteId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: workspaceKeys.all });
    },
  });
}

export function useBookmarks(projectId?: string) {
  return useQuery({
    queryKey: workspaceKeys.bookmarks(projectId),
    queryFn: () => workspaceApi.listBookmarks(projectId),
  });
}

export function useCreateBookmark() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: workspaceApi.createBookmark,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: workspaceKeys.all });
    },
  });
}

export function useFavorites() {
  return useQuery({
    queryKey: workspaceKeys.favorites(),
    queryFn: workspaceApi.listFavorites,
  });
}

export function useCreateFavorite() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: workspaceApi.createFavorite,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: workspaceKeys.all });
    },
  });
}

export function useTags(query?: string) {
  return useQuery({
    queryKey: workspaceKeys.tags(query),
    queryFn: () => workspaceApi.listTags(query),
  });
}

export function useCreateTag() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: workspaceApi.createTag,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: workspaceKeys.all });
    },
  });
}

export function useTagAssignments(params: {
  project_id?: string;
  document_id?: string;
  note_id?: string;
  bookmark_id?: string;
}) {
  return useQuery({
    queryKey: workspaceKeys.tagAssignments(params),
    queryFn: () => workspaceApi.listTagAssignments(params),
  });
}

export function useCreateTagAssignment() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: workspaceApi.createTagAssignment,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: workspaceKeys.all });
    },
  });
}

export function useReadingStatus(documentId: string) {
  return useQuery({
    queryKey: workspaceKeys.readingStatus(documentId),
    queryFn: () => workspaceApi.getReadingStatus(documentId),
    enabled: !!documentId,
  });
}

export function useUpdateReadingStatus(documentId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { status: "not_started" | "reading" | "completed"; progress_percent: number }) =>
      workspaceApi.updateReadingStatus(documentId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: workspaceKeys.readingStatus(documentId) });
      void queryClient.invalidateQueries({ queryKey: workspaceKeys.all });
    },
  });
}

export function useProjectActivity(projectId: string) {
  return useQuery({
    queryKey: workspaceKeys.activity(projectId),
    queryFn: () => workspaceApi.listProjectActivity(projectId),
    enabled: !!projectId,
  });
}

export function useGlobalSearch(query: string) {
  return useQuery({
    queryKey: workspaceKeys.globalSearch(query),
    queryFn: () => workspaceApi.globalSearch(query),
    enabled: query.trim().length > 0,
  });
}
