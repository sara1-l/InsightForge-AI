export type ResearchMode =
  | "quick_answer"
  | "deep_research"
  | "literature_review"
  | "survey_mode"
  | "compare_mode"
  | "learning_mode"
  | "beginner_mode";

export type AgentStatus =
  | "pending"
  | "planning"
  | "executing"
  | "completed"
  | "failed"
  | "cancelled";

export type StepStatus = "pending" | "running" | "completed" | "failed" | "skipped";

export interface AgentPlanStep {
  step_id: string;
  step_number: number;
  title: string;
  tool_name: string;
  description?: string | null;
  rationale?: string | null;
  status: StepStatus;
  progress_message?: string | null;
  documents_used: string[];
  artifact_type?: string | null;
  artifact_id?: string | null;
}

export interface AgentStepDetail extends AgentPlanStep {
  output_data?: Record<string, unknown> | null;
}

export interface AgentSession {
  id: string;
  project_id: string;
  goal: string;
  research_mode: ResearchMode;
  status: AgentStatus;
  plan: AgentPlanStep[];
  memory: Record<string, unknown>;
  document_ids?: string[] | null;
  final_output?: Record<string, unknown> | null;
  tools_used: string[];
  documents_used: string[];
  error_message?: string | null;
  created_at: string;
  updated_at: string;
}

export interface AgentSessionDetail extends AgentSession {
  steps: AgentStepDetail[];
}

export interface AgentSessionListItem {
  id: string;
  project_id: string;
  goal: string;
  research_mode: ResearchMode;
  status: AgentStatus;
  created_at: string;
  updated_at: string;
}

export interface StartAgentRequest {
  goal: string;
  research_mode?: ResearchMode;
  document_ids?: string[];
  custom_instructions?: string;
}

export const RESEARCH_MODE_LABELS: Record<ResearchMode, string> = {
  quick_answer: "Quick Answer",
  deep_research: "Deep Research",
  literature_review: "Literature Review",
  survey_mode: "Survey Mode",
  compare_mode: "Compare Mode",
  learning_mode: "Learning Mode",
  beginner_mode: "Beginner Mode",
};
