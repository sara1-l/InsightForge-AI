export type DiscoveryDocumentType =
  | "research_paper"
  | "news"
  | "technical_documentation"
  | "government_report"
  | "dataset"
  | "other";

export type DiscoverySortBy = "relevance" | "date" | "citations";

export interface DiscoverySearchRequest {
  topic: string;
  document_types?: DiscoveryDocumentType[];
  sort_by?: DiscoverySortBy;
  provider_ids?: string[];
  max_results?: number;
}

export interface DiscoveryResult {
  external_id: string;
  source: string;
  title: string;
  authors: string[];
  publication_date: string | null;
  abstract: string | null;
  document_type: DiscoveryDocumentType;
  url: string;
  pdf_url: string | null;
  trust_score: number;
  tags: string[];
  citation_count?: number | null;
  metadata?: Record<string, unknown>;
}

export interface ResearchOverview {
  topic_overview: string;
  popular_research_areas: string[];
  important_technologies: string[];
  key_researchers: string[];
  emerging_trends: string[];
  suggested_reading_order: string[];
}

export interface TopicChainItem {
  topic: string;
  level: string;
}

export interface RelatedTopics {
  related: string[];
  prerequisites: string[];
  advanced: string[];
  topic_chain: TopicChainItem[];
}

export interface DiscoverySearchResponse {
  search_id: string;
  topic: string;
  query: string;
  results: DiscoveryResult[];
  overview: ResearchOverview | null;
  related_topics: RelatedTopics | null;
  providers_used: string[];
  total_results: number;
}

export interface DiscoverySearchSummary {
  id: string;
  topic: string;
  query: string;
  is_favorite: boolean;
  total_results: number;
  created_at: string;
}

export interface DiscoveryImportRead {
  id: string;
  project_id: string;
  document_id: string | null;
  external_id: string;
  source: string;
  title: string;
  status: string;
  error_message: string | null;
  created_at: string;
}

export interface DiscoveryHistoryResponse {
  recent: DiscoverySearchSummary[];
  favorites: DiscoverySearchSummary[];
  imported: DiscoveryImportRead[];
}

export interface DiscoveryProviderInfo {
  id: string;
  name: string;
}

export interface DiscoveryImportRequest {
  project_id: string;
  search_id?: string | null;
  items: { external_id: string }[];
}

export interface DiscoveryImportResponse {
  imports: DiscoveryImportRead[];
}
