export type ChatAction =
  | "chat"
  | "explain_document"
  | "summarize_document"
  | "key_findings"
  | "important_numbers"
  | "generate_notes"
  | "generate_mcqs"
  | "generate_interview_questions";

export interface ChatCitation {
  document_id: string;
  document_title: string;
  chunk_id: string;
  chunk_index: number;
  similarity_score: number;
  similarity_percent?: number;
  excerpt?: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | string;
  content: string;
  action: ChatAction | string;
  confidence: "high" | "medium" | "low" | null;
  low_confidence: boolean;
  citations: ChatCitation[];
  created_at: string;
}

export interface ChatResponse {
  session_id: string;
  message: ChatMessage;
  user_message_id: string;
}

export interface ChatHistory {
  session_id: string;
  project_id: string;
  document_id: string | null;
  scope: "project" | "document";
  title: string;
  messages: ChatMessage[];
}

export interface ChatSessionSummary {
  session_id: string;
  title: string;
  scope: string;
  document_id: string | null;
  updated_at: string;
}

export interface ChatRequestPayload {
  message: string;
  session_id?: string;
  project_id?: string;
  action?: ChatAction;
}

export interface DocumentChatRequestPayload extends ChatRequestPayload {
  project_id: string;
}

export const QUICK_ACTIONS: { action: ChatAction; label: string; message: string }[] = [
  { action: "explain_document", label: "Explain Document", message: "Explain this document clearly." },
  { action: "chat", label: "Explain Like a Beginner", message: "Explain this like I am a beginner." },
  { action: "summarize_document", label: "Summarize", message: "Summarize the key content." },
  { action: "key_findings", label: "Key Findings", message: "What are the key findings?" },
  { action: "chat", label: "Methodology", message: "What methodology or approach was used?" },
  { action: "chat", label: "Limitations", message: "What limitations are mentioned?" },
  { action: "chat", label: "Future Work", message: "What future work is suggested?" },
  { action: "chat", label: "Technologies", message: "What technologies or tools are used?" },
  { action: "chat", label: "Compare Findings", message: "Compare findings across documents." },
  { action: "important_numbers", label: "Important Numbers", message: "List important numbers and metrics." },
  { action: "generate_notes", label: "Study Notes", message: "Generate structured study notes." },
  { action: "generate_mcqs", label: "MCQs", message: "Generate multiple-choice questions with answers." },
];
