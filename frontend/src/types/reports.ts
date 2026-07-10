export type ReportType =
  | "literature_review"
  | "project_report"
  | "research_gap"
  | "comparison"
  | "study_material"
  | "presentation";

export type CitationStyle = "ieee" | "apa" | "mla" | "chicago";

export type WritingStyle =
  | "academic"
  | "technical"
  | "beginner_friendly"
  | "business"
  | "executive_summary"
  | "bullet_format";

export type ReportStatus = "pending" | "generating" | "completed" | "failed";

export interface ReportSection {
  section_id: string;
  title: string;
  content: string;
  cited_documents: string[];
  disagreement_note?: string | null;
}

export interface ReportReference {
  key: string;
  document_id: string;
  document_title: string;
  formatted: string;
}

export interface ReportContent {
  title: string;
  abstract?: string | null;
  sections: ReportSection[];
  references: ReportReference[];
  metadata: Record<string, unknown>;
}

export interface ReportVersion {
  id: string;
  version_number: number;
  content: ReportContent;
  edited_content?: ReportContent | null;
  quality_report?: Record<string, unknown> | null;
  generation_notes?: string | null;
  created_at: string;
}

export interface ResearchReport {
  id: string;
  project_id: string;
  report_type: ReportType;
  citation_style: CitationStyle;
  writing_style: WritingStyle;
  title: string;
  document_ids?: string[] | null;
  status: ReportStatus;
  error_message?: string | null;
  current_version_number: number;
  current_version?: ReportVersion | null;
  created_at: string;
  updated_at: string;
}

export interface ResearchReportListItem {
  id: string;
  project_id: string;
  report_type: ReportType;
  title: string;
  status: ReportStatus;
  current_version_number: number;
  created_at: string;
  updated_at: string;
}

export interface GenerateReportRequest {
  report_type: ReportType;
  citation_style?: CitationStyle;
  writing_style?: WritingStyle;
  document_ids?: string[];
  title?: string;
  custom_instructions?: string;
}

export const REPORT_TYPE_LABELS: Record<ReportType, string> = {
  literature_review: "Literature Review",
  project_report: "Project Report",
  research_gap: "Research Gap Report",
  comparison: "Comparison Report",
  study_material: "Study Material",
  presentation: "Presentation",
};

export const CITATION_STYLE_LABELS: Record<CitationStyle, string> = {
  ieee: "IEEE",
  apa: "APA",
  mla: "MLA",
  chicago: "Chicago",
};

export const WRITING_STYLE_LABELS: Record<WritingStyle, string> = {
  academic: "Academic",
  technical: "Technical",
  beginner_friendly: "Beginner Friendly",
  business: "Business",
  executive_summary: "Executive Summary",
  bullet_format: "Bullet Format",
};

export const EXPORT_FORMATS = ["pdf", "docx", "markdown", "html", "json"] as const;
export type ExportFormat = (typeof EXPORT_FORMATS)[number];
