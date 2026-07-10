export type IntelligenceStatus = "pending" | "processing" | "completed" | "failed";

export interface EvidenceCitation {
  document_id: string;
  document_title: string;
  chunk_index?: number | null;
  excerpt: string;
  similarity_score?: number | null;
}

export interface TrendItem {
  name: string;
  count: number;
  document_titles: string[];
}

export interface TrendAnalysis {
  common_topics: TrendItem[];
  algorithms: TrendItem[];
  technologies: TrendItem[];
  datasets: TrendItem[];
  limitations: TrendItem[];
  emerging_areas: TrendItem[];
}

export interface ResearchGap {
  topic: string;
  description: string;
  gap_type: string;
  evidence: EvidenceCitation[];
  confidence: string;
}

export interface GapAnalysisResult {
  missing_topics: ResearchGap[];
  weakly_studied_areas: ResearchGap[];
  contradictory_findings: ResearchGap[];
  future_opportunities: ResearchGap[];
  low_confidence: boolean;
}

export interface Recommendation {
  title: string;
  description: string;
  category: string;
  rationale: string;
  evidence: EvidenceCitation[];
  confidence: string;
}

export interface RecommendationsResult {
  future_research_directions: Recommendation[];
  suggested_experiments: Recommendation[];
  related_topics: Recommendation[];
  recommended_papers: Recommendation[];
  learning_roadmap: Recommendation[];
  low_confidence: boolean;
}

export interface ProjectSynthesis {
  executive_summary: string;
  key_findings: string[];
  consensus: string[];
  disagreements: string[];
  important_numbers: string[];
  overall_conclusion: string;
  documents_analyzed: string[];
  citations: EvidenceCitation[];
  confidence: string;
  low_confidence: boolean;
}

export interface ComparisonFieldRow {
  field: string;
  values: Record<string, string | null>;
}

export interface DocumentComparisonSummary {
  document_id: string;
  document_title: string;
  main_topic?: string | null;
  document_type?: string | null;
}

export interface ComparisonResult {
  documents: DocumentComparisonSummary[];
  rows: ComparisonFieldRow[];
  differences: string[];
  citations: EvidenceCitation[];
}

export interface ProjectIntelligenceSnapshot {
  synthesis?: ProjectSynthesis | null;
  trends?: TrendAnalysis | null;
  gaps?: GapAnalysisResult | null;
  recommendations?: RecommendationsResult | null;
  top_technologies: TrendItem[];
  top_algorithms: TrendItem[];
  top_concepts: TrendItem[];
  document_count: number;
  analyzed_document_ids: string[];
}

export interface ProjectIntelligence {
  project_id: string;
  status: IntelligenceStatus;
  snapshot: ProjectIntelligenceSnapshot | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}
