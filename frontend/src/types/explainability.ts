export interface RetrievalChunkTrace {
  id: string;
  trace_id: string;
  document_id: string | null;
  chunk_id: string | null;
  chunk_index: number;
  page_number: number | null;
  retrieved_rank: number;
  similarity_score: number | null;
  similarity_percent: number | null;
  chunk_length: number | null;
  used_in_prompt: boolean;
  used_in_final_citation: boolean;
  highlighted_passage: string | null;
  metadata: Record<string, unknown>;
}

export interface AIResponseTrace {
  id: string;
  user_id: string;
  project_id: string | null;
  document_id: string | null;
  chat_session_id: string | null;
  chat_message_id: string | null;
  agent_session_id: string | null;
  report_id: string | null;
  surface: "chat" | "agent" | "report" | "discovery";
  question: string;
  final_answer: string;
  llm_provider: string | null;
  llm_model: string | null;
  embedding_model: string | null;
  retrieval_ms: number | null;
  llm_ms: number | null;
  total_ms: number | null;
  input_tokens: number | null;
  output_tokens: number | null;
  total_tokens: number | null;
  estimated_cost_usd: number | null;
  confidence_score: number | null;
  evidence_strength_score: number | null;
  citation_coverage_score: number | null;
  created_at: string;
  retrieval_chunks: RetrievalChunkTrace[];
}

export interface ExplainabilitySeriesPoint {
  trace_id: string;
  created_at: string;
  confidence_score: number | null;
  evidence_strength_score: number | null;
  citation_coverage_score: number | null;
}

export interface TraceDocumentSummary {
  document_id: string;
  document_title: string;
  citation_count: number;
  average_similarity_score: number | null;
  average_confidence_score: number | null;
}

export interface ExplainabilityOverview {
  trace_count: number;
  average_confidence_score: number | null;
  average_evidence_strength_score: number | null;
  average_citation_coverage_score: number | null;
  average_latency_ms: number | null;
  average_cost_usd: number | null;
  latest_traces: AIResponseTrace[];
  confidence_history: ExplainabilitySeriesPoint[];
  most_cited_documents: TraceDocumentSummary[];
}
