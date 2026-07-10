import { ChevronDown, ChevronRight, ShieldCheck } from "lucide-react";
import { useMemo, useState } from "react";
import { Badge, Button, Card, CardContent, Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/design-system";
import type { AIResponseTrace, RetrievalChunkTrace } from "@/types/explainability";
import { AnswerFooter } from "./AnswerFooter";
import { ConfidenceMeter } from "./ConfidenceMeter";
import { EvidenceStrengthBadge } from "./EvidenceStrengthBadge";
import { HallucinationWarning } from "./HallucinationWarning";
import { SourceDrawer } from "./SourceDrawer";
import { SourceInspector } from "./SourceInspector";
import {
  formatDuration,
  formatModelLabel,
  formatUsd,
  getEvidenceStrength,
  toPercent,
} from "../trustUtils";

interface AITrustPanelProps {
  trace: AIResponseTrace | null | undefined;
  projectId: string;
  documentTitles?: Record<string, string>;
  defaultCollapsed?: boolean;
}

export function AITrustPanel({
  trace,
  projectId,
  documentTitles,
  defaultCollapsed = true,
}: AITrustPanelProps) {
  const [collapsed, setCollapsed] = useState(defaultCollapsed);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedChunk, setSelectedChunk] = useState<RetrievalChunkTrace | null>(null);
  const evidence = getEvidenceStrength(trace);

  const documentsUsed = useMemo(() => {
    if (!trace) return 0;
    return new Set(
      trace.retrieval_chunks
        .map((chunk) => chunk.document_id)
        .filter((documentId): documentId is string => Boolean(documentId))
    ).size;
  }, [trace]);

  if (!trace) {
    return (
      <div className="mt-3 rounded-[var(--radius-lg)] border border-border/50 bg-muted/20 px-3 py-2 text-xs text-muted-foreground">
        Trust data is loading for this answer.
      </div>
    );
  }

  const usedChunks = trace.retrieval_chunks.filter((chunk) => chunk.used_in_final_citation).length;

  return (
    <>
      <Card className="mt-3 border-border/60 bg-white/70 shadow-[var(--shadow-xs)]">
        <CardContent className="space-y-4 p-4">
          <button
            type="button"
            onClick={() => setCollapsed((value) => !value)}
            className="flex w-full items-center justify-between gap-3 text-left"
          >
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-secondary" />
              <div>
                <p className="text-sm font-semibold text-foreground">AI Trust Panel</p>
                <p className="text-xs text-muted-foreground">
                  Why this answer was produced and what evidence supports it.
                </p>
              </div>
            </div>
            {collapsed ? (
              <ChevronRight className="h-4 w-4 text-muted-foreground" />
            ) : (
              <ChevronDown className="h-4 w-4 text-muted-foreground" />
            )}
          </button>

          {!collapsed && (
            <div className="space-y-4">
              <HallucinationWarning trace={trace} />

              <div className="grid gap-3 lg:grid-cols-[1.3fr_1fr]">
                <Card className="border-border/50 bg-muted/20 shadow-none">
                  <CardContent className="space-y-4 p-4">
                    <ConfidenceMeter score={trace.confidence_score} />
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-medium text-foreground">Evidence</span>
                      <EvidenceStrengthBadge trace={trace} />
                      <Badge variant="outline">{usedChunks} supporting chunks</Badge>
                    </div>
                  </CardContent>
                </Card>

                <div className="grid gap-3 sm:grid-cols-2">
                  <MetricCard label="Documents Used" value={String(documentsUsed)} hint="Distinct source documents" />
                  <MetricCard label="Chunks Retrieved" value={String(trace.retrieval_chunks.length)} hint={`${usedChunks} used in citations`} />
                  <MetricCard
                    label="Citation Coverage"
                    value={
                      toPercent(trace.citation_coverage_score) != null
                        ? `${toPercent(trace.citation_coverage_score)}%`
                        : "—"
                    }
                    hint={evidence.label}
                  />
                  <MetricCard label="Generation Time" value={formatDuration(trace.total_ms)} hint={`Retrieval ${formatDuration(trace.retrieval_ms)} · LLM ${formatDuration(trace.llm_ms)}`} />
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                <MetricCard label="Model Used" value={formatModelLabel(trace)} />
                <MetricCard label="Embedding Model" value={trace.embedding_model ?? "—"} />
                <MetricCard label="Estimated Cost" value={formatUsd(trace.estimated_cost_usd)} />
                <MetricCard label="Token Usage" value={trace.total_tokens != null ? `${trace.total_tokens}` : "—"} hint={`Input ${trace.input_tokens ?? "—"} · Output ${trace.output_tokens ?? "—"}`} />
                <MetricCard label="Retrieved" value={`${trace.retrieval_chunks.length} chunks`} hint="Vector search output" />
                <MetricCard label="Used" value={`${usedChunks} chunks`} hint="Chunks appearing in final citations" />
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Badge variant="outline">Ranking method: semantic similarity</Badge>
                    </TooltipTrigger>
                    <TooltipContent>Current retrieval ranking is unchanged from the existing pipeline.</TooltipContent>
                  </Tooltip>
                </TooltipProvider>
                <Badge variant="outline">Search time {formatDuration(trace.retrieval_ms)}</Badge>
                <Button variant="outline" size="sm" onClick={() => setDrawerOpen(true)}>
                  View Sources
                </Button>
              </div>

              <AnswerFooter trace={trace} />
            </div>
          )}
        </CardContent>
      </Card>

      <SourceDrawer
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        chunks={trace.retrieval_chunks}
        projectId={projectId}
        documentTitles={documentTitles}
        onInspectChunk={(chunk) => {
          setSelectedChunk(chunk);
          setDrawerOpen(false);
        }}
      />
      <SourceInspector
        open={selectedChunk != null}
        onClose={() => setSelectedChunk(null)}
        chunk={selectedChunk}
        projectId={projectId}
        documentTitle={
          selectedChunk?.document_id ? documentTitles?.[selectedChunk.document_id] : undefined
        }
      />
    </>
  );
}

function MetricCard({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <div className="rounded-[var(--radius-lg)] border border-border/50 bg-white/60 p-3">
      <p className="text-xs uppercase tracking-[0.12em] text-muted-foreground">{label}</p>
      <p className="mt-1 text-sm font-semibold text-foreground">{value}</p>
      {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}
