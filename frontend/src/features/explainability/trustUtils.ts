import type { AIResponseTrace } from "@/types/explainability";

export type ConfidenceTone = "success" | "warning" | "pending" | "error";
export type EvidenceLabel = "Strong Evidence" | "Moderate Evidence" | "Weak Evidence" | "Unknown";
export type EvidenceTone = "success" | "warning" | "pending" | "neutral";

export function toPercent(value: number | null | undefined): number | null {
  if (value == null || Number.isNaN(value)) return null;
  return Math.max(0, Math.min(100, Math.round(value * 100)));
}

export function getConfidenceLevel(score: number | null | undefined): {
  label: "Excellent" | "High" | "Medium" | "Low" | "Unknown";
  tone: ConfidenceTone;
  percent: number | null;
} {
  const percent = toPercent(score);
  if (percent == null) return { label: "Unknown", tone: "error", percent: null };
  if (percent >= 95) return { label: "Excellent", tone: "success", percent };
  if (percent >= 80) return { label: "High", tone: "success", percent };
  if (percent >= 60) return { label: "Medium", tone: "warning", percent };
  return { label: "Low", tone: "error", percent };
}

export function getEvidenceStrength(trace: AIResponseTrace | null | undefined): {
  label: EvidenceLabel;
  tone: EvidenceTone;
  supportingChunks: number;
} {
  if (!trace) return { label: "Unknown", tone: "neutral", supportingChunks: 0 };
  const evidence = trace.evidence_strength_score ?? 0;
  const citationCoverage = trace.citation_coverage_score ?? 0;
  const supportingChunks = trace.retrieval_chunks.filter(
    (chunk) => chunk.used_in_final_citation
  ).length;

  if (evidence >= 0.8 && citationCoverage >= 0.6 && supportingChunks >= 2) {
    return { label: "Strong Evidence", tone: "success", supportingChunks };
  }
  if (evidence >= 0.6 && citationCoverage >= 0.35 && supportingChunks >= 1) {
    return { label: "Moderate Evidence", tone: "warning", supportingChunks };
  }
  if (trace.retrieval_chunks.length > 0) {
    return { label: "Weak Evidence", tone: "pending", supportingChunks };
  }
  return { label: "Unknown", tone: "neutral", supportingChunks };
}

export function shouldWarnHallucinationRisk(trace: AIResponseTrace | null | undefined): boolean {
  if (!trace) return false;
  const confidence = toPercent(trace.confidence_score) ?? 0;
  const evidence = getEvidenceStrength(trace).label;
  const citationCoverage = toPercent(trace.citation_coverage_score) ?? 0;
  return confidence < 60 || evidence === "Weak Evidence" || citationCoverage < 35;
}

export function formatDuration(ms: number | null | undefined): string {
  if (ms == null) return "—";
  if (ms < 1000) return `${Math.round(ms)} ms`;
  return `${(ms / 1000).toFixed(1)} s`;
}

export function formatUsd(value: number | null | undefined): string {
  if (value == null) return "—";
  if (value === 0) return "$0.00";
  if (value < 0.01) return `$${value.toFixed(4)}`;
  return `$${value.toFixed(2)}`;
}

export function formatModelLabel(trace: AIResponseTrace | null | undefined): string {
  if (!trace) return "—";
  const provider = trace.llm_provider ?? "Unknown provider";
  const model = trace.llm_model ?? "Unknown model";
  return `${provider} -> ${model}`;
}
