export type NoteSourceType = "project" | "document" | "ai_response";
export type NoteFormat = "markdown";
export type BookmarkTargetType = "chat_message" | "discovery_result" | "document" | "search_result";
export type FavoriteTargetType = "project" | "document" | "discovery_result";
export type TagTargetType = "project" | "document" | "note" | "bookmark" | "discovery_result";
export type ReadingState = "not_started" | "reading" | "completed";

export interface WorkspaceNote {
  id: string;
  project_id: string | null;
  document_id: string | null;
  chat_message_id: string | null;
  source_type: NoteSourceType;
  title: string;
  content: string;
  format: NoteFormat;
  created_at: string;
  updated_at: string;
}

export interface Bookmark {
  id: string;
  project_id: string | null;
  document_id: string | null;
  target_type: BookmarkTargetType;
  target_id: string;
  title: string;
  summary: string | null;
  url: string | null;
  snapshot: Record<string, unknown>;
  created_at: string;
}

export interface Favorite {
  id: string;
  project_id: string | null;
  document_id: string | null;
  target_type: FavoriteTargetType;
  target_id: string;
  title: string;
  created_at: string;
}

export interface Tag {
  id: string;
  name: string;
  color: string | null;
  created_at: string;
}

export interface TagAssignment {
  id: string;
  tag_id: string;
  target_type: TagTargetType;
  target_id: string;
  project_id: string | null;
  document_id: string | null;
  note_id: string | null;
  bookmark_id: string | null;
  created_at: string;
}

export interface ReadingStatus {
  document_id: string;
  status: ReadingState;
  progress_percent: number;
  updated_at: string;
}

export interface ActivityLog {
  id: string;
  project_id: string | null;
  document_id: string | null;
  activity_type: string;
  title: string;
  description: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface ProjectDashboardSummary {
  project_id: string;
  total_documents: number;
  ai_generated_summaries: number;
  notes_count: number;
  bookmarks_count: number;
  tags_count: number;
  imported_papers: number;
  reading_completed: number;
  reading_in_progress: number;
  recent_activity: ActivityLog[];
  top_tags: string[];
}

export interface GlobalSearchResult {
  entity_type: string;
  entity_id: string;
  title: string;
  subtitle: string | null;
  project_id: string | null;
  document_id: string | null;
}

export interface GlobalSearchResponse {
  query: string;
  results: GlobalSearchResult[];
}
