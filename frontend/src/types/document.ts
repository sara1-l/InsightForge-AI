export type DocumentStatus = "pending" | "processing" | "completed" | "failed";

export interface DocumentTrustBadge {
  id: string;
  label: string;
  tone: string;
  detail: string | null;
}

export interface Document {
  id: string;
  project_id: string;
  user_id: string;
  title: string;
  original_filename: string;
  mime_type: string;
  file_size: number;
  storage_path: string;
  status: DocumentStatus;
  error_message: string | null;
  metadata: Record<string, unknown>;
  trust_badges: DocumentTrustBadge[];
  created_at: string;
  updated_at: string;
}

export interface DocumentList {
  items: Document[];
  total: number;
}

export interface DocumentText {
  document_id: string;
  text: string;
  status: DocumentStatus;
  extraction_method: string | null;
}

export interface DocumentTables {
  document_id: string;
  tables: DocumentTable[];
  table_count: number;
}

export interface DocumentTable {
  name: string;
  headers: string[];
  rows: string[][];
  row_count?: number;
  column_count?: number;
  page?: number;
}

export interface DocumentMetadata {
  document_id: string;
  metadata: Record<string, unknown>;
}

export interface ProcessingStatus {
  document_id: string;
  status: DocumentStatus;
  error_message: string | null;
  is_complete: boolean;
  has_text: boolean;
  has_tables: boolean;
}

export type ProcessingEventType =
  | "upload_started"
  | "extraction_started"
  | "extraction_completed"
  | "ocr_triggered"
  | "ocr_completed"
  | "table_extraction_completed"
  | "processing_completed"
  | "processing_failed";

export interface ProcessingLog {
  id: string;
  event_type: ProcessingEventType;
  message: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface ProcessingLogList {
  items: ProcessingLog[];
  total: number;
}
