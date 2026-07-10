import type { AIResponseTrace } from "@/types/explainability";

export interface PipelineStage {
  stage: string;
  label: string;
  status: string;
  duration_ms: number | null;
  metadata: Record<string, unknown>;
}

export interface DebugTimelineEvent {
  timestamp: string;
  label: string;
  stage: string | null;
  metadata: Record<string, unknown>;
}

export interface PromptInspector {
  system_prompt_summary: string | null;
  retrieved_context_preview: string | null;
  document_count: number;
  chunk_count: number;
  estimated_context_tokens: number | null;
  retrieval_query: string | null;
}

export interface ModelObservability {
  provider: string | null;
  model: string | null;
  embedding_model: string | null;
  latency_ms: number | null;
  input_tokens: number | null;
  output_tokens: number | null;
  total_tokens: number | null;
  estimated_cost_usd: number | null;
  temperature: number | null;
  context_window_used: number | null;
}

export interface PerformanceSegment {
  label: string;
  duration_ms: number;
  percent: number;
}

export interface PerformanceProfiler {
  segments: PerformanceSegment[];
  total_ms: number;
}

export interface DebugError {
  id: string;
  timestamp: string;
  severity: string;
  category: string;
  message: string;
  project_id: string | null;
  document_id: string | null;
  trace_id: string | null;
  agent_session_id: string | null;
  suggested_fix: string | null;
}

export interface ToolExecution {
  order: number;
  tool_name: string;
  status: string;
  duration_ms: number | null;
  input_summary: string | null;
  output_summary: string | null;
  retry_count: number;
  success: boolean;
}

export interface RetrievalDebugChunk {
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
  document_title: string | null;
  chunk_text_preview: string | null;
}

export interface TraceDebug {
  trace: AIResponseTrace;
  pipeline: PipelineStage[];
  timeline: DebugTimelineEvent[];
  prompt_inspector: PromptInspector;
  model_observability: ModelObservability;
  performance: PerformanceProfiler;
  retrieval_chunks: RetrievalDebugChunk[];
  errors: DebugError[];
}

export interface AgentRunDebug {
  session_id: string;
  project_id: string;
  goal: string;
  status: string;
  pipeline: PipelineStage[];
  tool_executions: ToolExecution[];
  timeline: DebugTimelineEvent[];
  performance: PerformanceProfiler;
  errors: DebugError[];
  trace_id: string | null;
}

export interface ProjectDebugOverview {
  project_id: string;
  recent_traces: AIResponseTrace[];
  recent_errors: DebugError[];
  trace_count: number;
  agent_run_count: number;
}

export interface DebugSessionSummary {
  trace_id: string;
  chat_message_id: string | null;
  question: string;
  surface: string;
  created_at: string;
  total_ms: number | null;
  model: string | null;
}
