export type KnowledgeDocumentType =
  | "research_paper"
  | "business_report"
  | "technical_documentation"
  | "study_notes"
  | "other";

export type KnowledgeStatus = "pending" | "processing" | "completed" | "failed";

export type InsightAction =
  | "explain_beginner"
  | "technical_summary"
  | "executive_summary"
  | "bullet_summary"
  | "five_key_takeaways"
  | "study_notes"
  | "revision_notes"
  | "flashcards"
  | "mcqs"
  | "interview_questions"
  | "presentation_outline";

export interface NamedEntity {
  name: string;
  type: string;
}

export interface ImportantNumber {
  label: string;
  value: string;
  context?: string | null;
}

export interface TypeSpecificInsights {
  revenue?: string | null;
  growth?: string | null;
  risks?: string[] | null;
  architecture?: string | null;
  components?: string[] | null;
  workflow?: string | null;
  topics?: string[] | null;
  definitions?: string[] | null;
  important_concepts?: string[] | null;
}

export interface ExtractedKnowledge {
  main_topic?: string | null;
  document_type: KnowledgeDocumentType;
  problem_statement?: string | null;
  objectives?: string[] | null;
  methodology?: string | null;
  technologies_used?: string[] | null;
  dataset_used?: string | null;
  algorithms_mentioned?: string[] | null;
  key_findings?: string[] | null;
  results?: string | null;
  important_numbers?: ImportantNumber[] | null;
  limitations?: string[] | null;
  future_work?: string[] | null;
  keywords?: string[] | null;
  named_entities?: NamedEntity[] | null;
  references?: string[] | null;
  type_specific?: TypeSpecificInsights | null;
}

export interface DocumentKnowledge {
  document_id: string;
  status: KnowledgeStatus;
  confidence: "high" | "medium" | "low" | null;
  low_confidence: boolean;
  knowledge: ExtractedKnowledge | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface InsightCitation {
  chunk_index: number;
  similarity_score: number;
  excerpt: string;
}

export interface InsightActionResponse {
  action: InsightAction;
  content: string;
  confidence: "high" | "medium" | "low";
  low_confidence: boolean;
  citations: InsightCitation[];
}

export const SUMMARY_ACTIONS: { action: InsightAction; label: string }[] = [
  { action: "explain_beginner", label: "Explain Like I'm a Beginner" },
  { action: "technical_summary", label: "Technical Summary" },
  { action: "executive_summary", label: "Executive Summary" },
  { action: "bullet_summary", label: "Bullet Summary" },
  { action: "five_key_takeaways", label: "5 Key Takeaways" },
];

export const UTILITY_ACTIONS: { action: InsightAction; label: string }[] = [
  { action: "study_notes", label: "Study Notes" },
  { action: "revision_notes", label: "Revision Notes" },
  { action: "flashcards", label: "Flashcards" },
  { action: "mcqs", label: "MCQs" },
  { action: "interview_questions", label: "Interview Questions" },
  { action: "presentation_outline", label: "Presentation Outline" },
];

export const DOCUMENT_TYPE_LABELS: Record<KnowledgeDocumentType, string> = {
  research_paper: "Research Paper",
  business_report: "Business Report",
  technical_documentation: "Technical Documentation",
  study_notes: "Study Notes",
  other: "Other",
};
