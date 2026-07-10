import { apiClient } from "@/lib/api-client";
import type {
  ActivityLog,
  Bookmark,
  Favorite,
  GlobalSearchResponse,
  ProjectDashboardSummary,
  ReadingState,
  ReadingStatus,
  Tag,
  TagAssignment,
  WorkspaceNote,
} from "@/types/workspace";

export async function getProjectDashboard(projectId: string): Promise<ProjectDashboardSummary> {
  const response = await apiClient.get<ProjectDashboardSummary>(`/api/v1/projects/${projectId}/dashboard`);
  return response.data;
}

export async function listNotes(params: {
  project_id?: string;
  document_id?: string;
  chat_message_id?: string;
}): Promise<WorkspaceNote[]> {
  const response = await apiClient.get<WorkspaceNote[]>("/api/v1/workspace/notes", { params });
  return response.data;
}

export async function createNote(payload: {
  project_id?: string | null;
  document_id?: string | null;
  chat_message_id?: string | null;
  source_type: "project" | "document" | "ai_response";
  title: string;
  content?: string;
  format?: "markdown";
}): Promise<WorkspaceNote> {
  const response = await apiClient.post<WorkspaceNote>("/api/v1/workspace/notes", payload);
  return response.data;
}

export async function updateNote(
  noteId: string,
  payload: { title?: string; content?: string }
): Promise<WorkspaceNote> {
  const response = await apiClient.patch<WorkspaceNote>(`/api/v1/workspace/notes/${noteId}`, payload);
  return response.data;
}

export async function deleteNote(noteId: string): Promise<void> {
  await apiClient.delete(`/api/v1/workspace/notes/${noteId}`);
}

export async function listBookmarks(projectId?: string): Promise<Bookmark[]> {
  const response = await apiClient.get<Bookmark[]>("/api/v1/workspace/bookmarks", {
    params: projectId ? { project_id: projectId } : undefined,
  });
  return response.data;
}

export async function createBookmark(payload: {
  project_id?: string | null;
  document_id?: string | null;
  target_type: "chat_message" | "discovery_result" | "document" | "search_result";
  target_id: string;
  title: string;
  summary?: string | null;
  url?: string | null;
  snapshot?: Record<string, unknown>;
}): Promise<Bookmark> {
  const response = await apiClient.post<Bookmark>("/api/v1/workspace/bookmarks", payload);
  return response.data;
}

export async function deleteBookmark(bookmarkId: string): Promise<void> {
  await apiClient.delete(`/api/v1/workspace/bookmarks/${bookmarkId}`);
}

export async function listFavorites(): Promise<Favorite[]> {
  const response = await apiClient.get<Favorite[]>("/api/v1/workspace/favorites");
  return response.data;
}

export async function createFavorite(payload: {
  project_id?: string | null;
  document_id?: string | null;
  target_type: "project" | "document" | "discovery_result";
  target_id: string;
  title: string;
}): Promise<Favorite> {
  const response = await apiClient.post<Favorite>("/api/v1/workspace/favorites", payload);
  return response.data;
}

export async function deleteFavorite(favoriteId: string): Promise<void> {
  await apiClient.delete(`/api/v1/workspace/favorites/${favoriteId}`);
}

export async function listTags(query?: string): Promise<Tag[]> {
  const response = await apiClient.get<Tag[]>("/api/v1/workspace/tags", {
    params: query ? { query } : undefined,
  });
  return response.data;
}

export async function createTag(payload: { name: string; color?: string | null }): Promise<Tag> {
  const response = await apiClient.post<Tag>("/api/v1/workspace/tags", payload);
  return response.data;
}

export async function listTagAssignments(params: {
  project_id?: string;
  document_id?: string;
  note_id?: string;
  bookmark_id?: string;
}): Promise<TagAssignment[]> {
  const response = await apiClient.get<TagAssignment[]>("/api/v1/workspace/tag-assignments", { params });
  return response.data;
}

export async function createTagAssignment(payload: {
  tag_id: string;
  target_type: "project" | "document" | "note" | "bookmark" | "discovery_result";
  target_id: string;
  project_id?: string | null;
  document_id?: string | null;
  note_id?: string | null;
  bookmark_id?: string | null;
}): Promise<TagAssignment> {
  const response = await apiClient.post<TagAssignment>("/api/v1/workspace/tag-assignments", payload);
  return response.data;
}

export async function deleteTagAssignment(assignmentId: string): Promise<void> {
  await apiClient.delete(`/api/v1/workspace/tag-assignments/${assignmentId}`);
}

export async function getReadingStatus(documentId: string): Promise<ReadingStatus> {
  const response = await apiClient.get<ReadingStatus>(`/api/v1/documents/${documentId}/reading-status`);
  return response.data;
}

export async function updateReadingStatus(
  documentId: string,
  payload: { status: ReadingState; progress_percent: number }
): Promise<ReadingStatus> {
  const response = await apiClient.patch<ReadingStatus>(
    `/api/v1/documents/${documentId}/reading-status`,
    payload
  );
  return response.data;
}

export async function listProjectActivity(projectId: string): Promise<ActivityLog[]> {
  const response = await apiClient.get<ActivityLog[]>(`/api/v1/projects/${projectId}/activity`);
  return response.data;
}

export async function globalSearch(query: string): Promise<GlobalSearchResponse> {
  const response = await apiClient.get<GlobalSearchResponse>("/api/v1/workspace/search", {
    params: { q: query },
  });
  return response.data;
}
