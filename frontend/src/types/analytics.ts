export interface AnalyticsMetricPoint {
  date: string;
  value: number;
}

export interface AnalyticsCountPoint {
  date: string;
  count: number;
}

export interface AnalyticsCategoryValue {
  label: string;
  value: number;
}

export interface AnalyticsOverview {
  total_ai_questions: number;
  total_ai_responses: number;
  average_confidence: number | null;
  average_evidence_strength: number | null;
  average_citation_coverage: number | null;
  average_retrieval_similarity: number | null;
  average_latency_ms: number | null;
  average_response_time_ms: number | null;
  total_tokens_used: number;
  estimated_total_cost_usd: number;
  reports_generated: number;
  discovery_imports: number;
  daily_ai_usage: AnalyticsCountPoint[];
  questions_per_day: AnalyticsCountPoint[];
  token_usage_trend: AnalyticsMetricPoint[];
  confidence_trend: AnalyticsMetricPoint[];
  latency_trend: AnalyticsMetricPoint[];
  cost_trend: AnalyticsMetricPoint[];
  document_usage: AnalyticsCategoryValue[];
  most_asked_topics: AnalyticsCategoryValue[];
  most_used_documents: AnalyticsCategoryValue[];
  scoreboard: AnalyticsCategoryValue[];
}

export interface DocumentAnalyticsItem {
  document_id: string;
  document_title: string;
  status: string;
  times_retrieved: number;
  times_cited: number;
  average_similarity: number | null;
  average_confidence: number | null;
  last_used_at: string | null;
  trust_score: number;
  ocr_quality: string;
  metadata_quality: string;
  embedding_status: string;
  reading_status: string;
}

export interface DocumentAnalyticsResponse {
  documents: DocumentAnalyticsItem[];
}

export interface ProjectHealth {
  score: number;
  label: string;
  recommendations: string[];
  documents_indexed: number;
  ocr_success_rate: number;
  embedding_success_rate: number;
  metadata_completeness_rate: number;
  average_confidence: number | null;
  average_citation_coverage: number | null;
  duplicate_documents: number;
  missing_summaries: number;
  missing_embeddings: number;
}

export interface SearchAnalytics {
  most_common_queries: AnalyticsCategoryValue[];
  recent_queries: string[];
  query_frequency: AnalyticsCategoryValue[];
  average_retrieval_score: number | null;
  average_matching_documents: number | null;
}

export interface ProjectAnalytics {
  project_id: string;
  project_name: string;
  health: ProjectHealth;
  search_analytics: SearchAnalytics;
}

export interface UserInsights {
  most_active_day: string | null;
  favorite_ai_tool: string | null;
  most_used_search_query: string | null;
  average_chat_length: number | null;
  average_tokens_per_conversation: number | null;
  most_active_project: string | null;
  recent_activity: Array<{
    id: string;
    title: string;
    type: string;
    created_at: string;
  }>;
}

export interface UserAnalytics {
  insights: UserInsights;
}

export interface ModelAnalyticsItem {
  provider: string;
  model: string;
  usage_count: number;
  average_tokens: number | null;
  average_cost_usd: number | null;
  average_latency_ms: number | null;
}

export interface ModelAnalytics {
  most_used_model: string | null;
  provider_distribution: AnalyticsCategoryValue[];
  models: ModelAnalyticsItem[];
}

export interface TimelineEvent {
  id: string;
  kind: string;
  title: string;
  description: string | null;
  created_at: string;
  metadata: Record<string, unknown>;
}

export interface TimelineAnalytics {
  events: TimelineEvent[];
}
