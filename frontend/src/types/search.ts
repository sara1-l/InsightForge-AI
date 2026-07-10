export interface SemanticSearchRequest {
  query: string;
  project_id?: string;
  top_k?: number;
}

export interface SemanticSearchResult {
  chunk_id: string;
  document_id: string;
  document_title: string;
  chunk_index: number;
  chunk_text: string;
  similarity_score: number;
  similarity_percent?: number;
  rank?: number;
  match_highlights?: string[];
  char_count?: number;
  token_estimate?: number;
}

export interface DocumentResultGroup {
  document_id: string;
  document_title: string;
  best_similarity_score: number;
  best_similarity_percent: number;
  chunk_count: number;
  chunks: SemanticSearchResult[];
}

export interface SemanticSearchResponse {
  query: string;
  project_id?: string | null;
  results: SemanticSearchResult[];
  grouped_results?: DocumentResultGroup[];
  matched_document_count: number;
  searched_document_count: number;
  retrieval_ms?: number | null;
}

export interface DocumentRetrievalStats {
  document_id: string;
  document_title: string;
  status: string;
  chunk_count: number;
  embedding_count: number;
  is_indexed: boolean;
  avg_chunk_size?: number | null;
  processing_time?: number | null;
  extraction_method?: string | null;
}

export interface ProjectRetrievalStats {
  project_id: string;
  document_count: number;
  indexed_document_count: number;
  total_chunks: number;
  total_embeddings: number;
  avg_chunk_size?: number | null;
  avg_chunks_per_document?: number | null;
  embedding_model: string;
  embedding_dimension: number;
  chunk_size: number;
  chunk_overlap: number;
  documents: DocumentRetrievalStats[];
}

export interface ChunkDebug {
  chunk_id: string;
  chunk_index: number;
  chunk_text: string;
  chunk_metadata: Record<string, unknown>;
  char_count: number;
  token_estimate?: number | null;
  embedding_dimension: number;
  embedding_norm: number;
  embedding_preview: number[];
  has_embedding?: boolean;
  created_at: string;
}

export interface ProjectChunkOverviewItem extends ChunkDebug {
  document_id: string;
  document_title: string;
}

export interface ProjectChunksOverview {
  project_id: string;
  total_chunks: number;
  total_embeddings: number;
  chunks: ProjectChunkOverviewItem[];
}

export interface DocumentChunksDebug {
  document_id: string;
  document_title: string;
  chunk_count: number;
  embedding_count: number;
  chunks: ChunkDebug[];
}

export interface RetrievalInspectRequest {
  query: string;
  top_k?: number;
  simulate_llm?: boolean;
}

export interface RetrievalInspectChunk {
  chunk_id: string;
  document_id: string;
  document_title: string;
  chunk_index: number;
  rank: number;
  similarity_score: number;
  similarity_percent: number;
  char_count: number;
  token_estimate: number;
  match_highlights: string[];
  chunk_preview: string;
}

export interface RetrievalInspectResponse {
  query: string;
  project_id: string;
  embedding_model: string;
  embedding_dimension: number;
  embedding_preview: number[];
  documents_searched: number;
  chunks_searched: number;
  chunks_returned: number;
  retrieval_ms: number;
  embedding_ms: number;
  results: RetrievalInspectChunk[];
  grouped_by_document: DocumentResultGroup[];
  llm_context_preview?: string | null;
  llm_context_char_count?: number | null;
  llm_context_token_estimate?: number | null;
  llm_provider?: string | null;
  llm_model?: string | null;
  llm_response_preview?: string | null;
  llm_ms?: number | null;
  total_ms: number;
}
