import {
  AlertTriangle,
  Bug,
  Clock3,
  Cpu,
  Download,
  FileSearch,
  GitBranch,
  Wrench,
} from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  Badge,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  PageHeader,
  StatusChip,
} from "@/design-system";
import {
  useExportTraceDebug,
  useProjectDebugErrors,
  useProjectDebugOverview,
  useProjectDebugSessions,
  useTraceDebug,
} from "@/features/debug/hooks";
import { useProject } from "@/features/projects/hooks";
import { useDeveloperMode } from "@/features/settings/DeveloperModeProvider";
import { formatDuration, formatUsd } from "@/features/explainability/trustUtils";
import { getErrorMessage } from "@/lib/api-client";
import { formatDate } from "@/lib/utils";
import type { DebugError, PipelineStage, RetrievalDebugChunk } from "@/types/debug";

type DebugTab = "pipeline" | "retrieval" | "tools" | "timeline" | "errors" | "metrics";

const TABS: Array<{ id: DebugTab; label: string; icon: typeof Bug }> = [
  { id: "pipeline", label: "Pipeline", icon: GitBranch },
  { id: "retrieval", label: "Retrieval", icon: FileSearch },
  { id: "tools", label: "Tools", icon: Wrench },
  { id: "timeline", label: "Timeline", icon: Clock3 },
  { id: "errors", label: "Errors", icon: AlertTriangle },
  { id: "metrics", label: "Metrics", icon: Cpu },
];

export function AIDebugConsolePage() {
  const { id: projectId = "" } = useParams();
  const { settings } = useDeveloperMode();
  const [activeTab, setActiveTab] = useState<DebugTab>("pipeline");
  const [selectedTraceId, setSelectedTraceId] = useState<string | null>(null);

  const projectQuery = useProject(projectId);
  const overviewQuery = useProjectDebugOverview(projectId);
  const sessionsQuery = useProjectDebugSessions(projectId);
  const errorsQuery = useProjectDebugErrors(projectId);
  const exportMutation = useExportTraceDebug();

  const sessions = sessionsQuery.data ?? [];
  const activeTraceId = selectedTraceId ?? sessions[0]?.trace_id ?? null;
  const traceDebugQuery = useTraceDebug(activeTraceId);
  const debug = traceDebugQuery.data;

  async function handleExport(format: "csv" | "json" | "pdf") {
    if (!activeTraceId) return;
    const blob = await exportMutation.mutateAsync({ traceId: activeTraceId, format });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `debug-${activeTraceId}.${format}`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  if (!settings.enabled) {
    return (
      <div className="space-y-6">
        <PageHeader
          backHref={`/projects/${projectId}`}
          backLabel="← Back to project"
          title="AI Debug Console"
          description="Developer observability for AI pipeline execution."
        />
        <EmptyState
          title="Developer Mode is disabled"
          description="Enable Developer Mode in Settings to inspect AI pipeline stages, retrieval, timings, and errors."
          action={
            <Button asChild>
              <Link to="/settings">Open Settings</Link>
            </Button>
          }
          className="min-h-[320px]"
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        backHref={`/projects/${projectId}`}
        backLabel="← Back to project"
        title="AI Debug Console"
        description={`Pipeline visualization, retrieval inspection, and performance profiling for ${projectQuery.data?.name ?? "project"}.`}
        actions={
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={!activeTraceId || exportMutation.isPending}
              onClick={() => void handleExport("json")}
            >
              <Download className="mr-1 h-4 w-4" />
              JSON
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={!activeTraceId || exportMutation.isPending}
              onClick={() => void handleExport("csv")}
            >
              CSV
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={!activeTraceId || exportMutation.isPending}
              onClick={() => void handleExport("pdf")}
            >
              PDF
            </Button>
          </div>
        }
      />

      {(overviewQuery.error || sessionsQuery.error || errorsQuery.error || traceDebugQuery.error) && (
        <p className="text-destructive">
          {getErrorMessage(
            overviewQuery.error ?? sessionsQuery.error ?? errorsQuery.error ?? traceDebugQuery.error
          )}
        </p>
      )}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Traces" value={String(overviewQuery.data?.trace_count ?? 0)} />
        <MetricCard label="Agent Runs" value={String(overviewQuery.data?.agent_run_count ?? 0)} />
        <MetricCard label="Errors" value={String(errorsQuery.data?.length ?? 0)} />
        <MetricCard
          label="Selected Latency"
          value={debug?.performance.total_ms ? formatDuration(debug.performance.total_ms) : "—"}
        />
      </section>

      <Card hoverable>
        <CardHeader>
          <CardTitle>Recent AI Sessions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {sessions.length === 0 ? (
            <p className="text-sm text-muted-foreground">No traced AI sessions yet. Ask a question in chat first.</p>
          ) : (
            sessions.map((session) => (
              <button
                key={session.trace_id}
                type="button"
                onClick={() => setSelectedTraceId(session.trace_id)}
                className={`flex w-full items-start justify-between gap-3 rounded-[var(--radius-md)] border px-3 py-2 text-left transition-colors ${
                  activeTraceId === session.trace_id
                    ? "border-accent bg-accent/10"
                    : "border-border/50 bg-muted/20 hover:bg-muted/30"
                }`}
              >
                <div>
                  <p className="text-sm font-medium text-foreground">{session.question}</p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {session.surface} · {session.model ?? "unknown model"} · {formatDate(session.created_at)}
                  </p>
                </div>
                <Badge variant="outline">{session.total_ms ? formatDuration(session.total_ms) : "—"}</Badge>
              </button>
            ))
          )}
        </CardContent>
      </Card>

      <div className="flex flex-wrap gap-2">
        {TABS.map((tab) => (
          <Button
            key={tab.id}
            variant={activeTab === tab.id ? "default" : "outline"}
            size="sm"
            onClick={() => setActiveTab(tab.id)}
          >
            <tab.icon className="mr-1 h-4 w-4" />
            {tab.label}
          </Button>
        ))}
      </div>

      {!debug ? (
        <EmptyState
          title="Select a traced session"
          description="Choose a recent AI session above to inspect its pipeline and retrieval details."
          className="min-h-[280px]"
        />
      ) : (
        <>
          {activeTab === "pipeline" && (
            <PipelineVisualizer stages={debug.pipeline} performance={debug.performance} />
          )}
          {activeTab === "retrieval" && settings.showRetrievalDetails && (
            <RetrievalInspector
              chunks={debug.retrieval_chunks}
              promptInspector={debug.prompt_inspector}
              embeddingModel={debug.model_observability.embedding_model}
              retrievalMs={debug.trace.retrieval_ms}
            />
          )}
          {activeTab === "tools" && settings.showToolCalls && (
            <Card hoverable>
              <CardHeader>
                <CardTitle>Tool Execution</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">
                  Chat interactions use the RAG pipeline directly. Open an agent run from the Research Agent page for
                  multi-tool execution traces.
                </p>
                <div className="mt-4 rounded-[var(--radius-md)] border border-border/50 bg-muted/20 p-3">
                  <p className="text-sm font-medium text-foreground">Detected intent</p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {(debug.pipeline.find((stage) => stage.stage === "intent_detection")?.metadata.intent as string) ??
                      "chat"}
                  </p>
                </div>
              </CardContent>
            </Card>
          )}
          {activeTab === "timeline" && <SessionTimeline events={debug.timeline} />}
          {activeTab === "errors" && <ErrorConsole errors={errorsQuery.data ?? debug.errors} />}
          {activeTab === "metrics" && (
            <MetricsPanel debug={debug} showTokens={settings.showTokenUsage} showCost={settings.showCostEstimates} />
          )}
        </>
      )}
    </div>
  );
}

function PipelineVisualizer({
  stages,
  performance,
}: {
  stages: PipelineStage[];
  performance: { segments: Array<{ label: string; duration_ms: number; percent: number }>; total_ms: number };
}) {
  return (
    <div className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
      <Card hoverable>
        <CardHeader>
          <CardTitle>AI Pipeline</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {stages.map((stage, index) => (
            <div key={`${stage.stage}-${index}`} className="relative flex gap-3 pb-3 last:pb-0">
              {index < stages.length - 1 && (
                <span
                  aria-hidden
                  className="absolute left-[11px] top-6 h-[calc(100%-0.5rem)] w-px bg-border"
                />
              )}
              <StageStatus status={stage.status} />
              <div className="min-w-0 flex-1 rounded-[var(--radius-md)] border border-border/50 bg-muted/20 px-3 py-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-medium text-foreground">{stage.label}</p>
                  <div className="flex items-center gap-2">
                    {stage.duration_ms != null && (
                      <Badge variant="outline">{formatDuration(stage.duration_ms)}</Badge>
                    )}
                    <StatusChip status={stageTone(stage.status)}>{stage.status}</StatusChip>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card hoverable>
        <CardHeader>
          <CardTitle>Performance Profiler</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-muted-foreground">
            Total execution time: <span className="font-medium text-foreground">{formatDuration(performance.total_ms)}</span>
          </p>
          {performance.segments.map((segment) => (
            <div key={segment.label}>
              <div className="mb-1 flex justify-between text-xs">
                <span>{segment.label}</span>
                <span className="text-muted-foreground">
                  {formatDuration(segment.duration_ms)} · {segment.percent}%
                </span>
              </div>
              <div className="h-2 rounded-full bg-muted">
                <div
                  className="h-2 rounded-full bg-accent"
                  style={{ width: `${Math.max(segment.percent, 4)}%` }}
                />
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

function RetrievalInspector({
  chunks,
  promptInspector,
  embeddingModel,
  retrievalMs,
}: {
  chunks: RetrievalDebugChunk[];
  promptInspector: {
    system_prompt_summary: string | null;
    retrieved_context_preview: string | null;
    document_count: number;
    chunk_count: number;
    estimated_context_tokens: number | null;
    retrieval_query: string | null;
  };
  embeddingModel: string | null;
  retrievalMs: number | null;
}) {
  const [expandedId, setExpandedId] = useState<string | null>(null);

  return (
    <div className="grid gap-6 xl:grid-cols-[1fr_1.1fr]">
      <Card hoverable>
        <CardHeader>
          <CardTitle>Prompt Inspector</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <MiniStat label="Retrieval Query" value={promptInspector.retrieval_query ?? "—"} />
          <MiniStat label="Documents" value={String(promptInspector.document_count)} />
          <MiniStat label="Chunks" value={String(promptInspector.chunk_count)} />
          <MiniStat
            label="Estimated Context Tokens"
            value={promptInspector.estimated_context_tokens?.toLocaleString() ?? "—"}
          />
          <MiniStat label="Embedding Model" value={embeddingModel ?? "—"} />
          <MiniStat label="Retrieval Time" value={retrievalMs != null ? formatDuration(retrievalMs) : "—"} />
          <div className="rounded-[var(--radius-md)] border border-border/50 bg-muted/20 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-muted-foreground">System Prompt Summary</p>
            <p className="mt-2 text-sm text-foreground">
              {promptInspector.system_prompt_summary ?? "No prompt preview stored for this interaction."}
            </p>
          </div>
          <div className="rounded-[var(--radius-md)] border border-border/50 bg-muted/20 p-3">
            <p className="text-xs uppercase tracking-[0.12em] text-muted-foreground">Retrieved Context Preview</p>
            <p className="mt-2 whitespace-pre-wrap text-sm text-foreground">
              {promptInspector.retrieved_context_preview ?? "No context preview available."}
            </p>
          </div>
        </CardContent>
      </Card>

      <Card hoverable>
        <CardHeader>
          <CardTitle>Retrieval Visualizer</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {chunks.length === 0 ? (
            <p className="text-sm text-muted-foreground">No retrieval chunks recorded for this trace.</p>
          ) : (
            chunks.map((chunk) => (
              <div
                key={chunk.id}
                className={`rounded-[var(--radius-md)] border p-3 ${
                  chunk.used_in_prompt ? "border-accent/50 bg-accent/5" : "border-border/50 bg-muted/20"
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <p className="text-sm font-medium text-foreground">
                      #{chunk.retrieved_rank} {chunk.document_title ?? "Document"}
                    </p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      Similarity {chunk.similarity_percent ?? "—"}% · Length {chunk.chunk_length ?? "—"}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    {chunk.used_in_prompt && <Badge variant="outline">Used in prompt</Badge>}
                    {chunk.used_in_final_citation && <Badge variant="outline">Cited</Badge>}
                  </div>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  className="mt-2"
                  onClick={() => setExpandedId(expandedId === chunk.id ? null : chunk.id)}
                >
                  {expandedId === chunk.id ? "Hide chunk" : "Expand chunk"}
                </Button>
                {expandedId === chunk.id && (
                  <p className="mt-2 whitespace-pre-wrap text-sm text-muted-foreground">
                    {chunk.chunk_text_preview ?? chunk.highlighted_passage ?? "No preview available."}
                  </p>
                )}
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function SessionTimeline({ events }: { events: Array<{ timestamp: string; label: string; stage: string | null }> }) {
  return (
    <Card hoverable>
      <CardHeader>
        <CardTitle>Session Timeline</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="max-h-[480px] space-y-0 overflow-y-auto pr-2">
          {events.map((event, index) => (
            <div key={`${event.label}-${index}`} className="relative flex gap-4 pb-5 last:pb-0">
              {index < events.length - 1 && (
                <span aria-hidden className="absolute left-[7px] top-4 h-[calc(100%-0.25rem)] w-px bg-border" />
              )}
              <span className="relative z-10 mt-1.5 h-3.5 w-3.5 shrink-0 rounded-full border-2 border-accent bg-background" />
              <div className="min-w-0 flex-1 rounded-[var(--radius-md)] border border-border/50 bg-muted/20 px-3 py-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-medium text-foreground">{event.label}</p>
                  {event.stage && <Badge variant="outline">{event.stage}</Badge>}
                </div>
                <p className="mt-1 text-xs text-muted-foreground">{formatDate(event.timestamp)}</p>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

function ErrorConsole({ errors }: { errors: DebugError[] }) {
  return (
    <Card hoverable>
      <CardHeader>
        <CardTitle>AI Error Console</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {errors.length === 0 ? (
          <p className="text-sm text-muted-foreground">No recent AI or processing errors for this project.</p>
        ) : (
          errors.map((error) => (
            <div
              key={error.id}
              className="rounded-[var(--radius-md)] border border-border/50 bg-muted/20 px-3 py-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-medium text-foreground">{error.message}</p>
                <StatusChip status={error.severity === "error" ? "error" : "warning"}>
                  {error.severity}
                </StatusChip>
              </div>
              <p className="mt-1 text-xs text-muted-foreground">
                {error.category} · {formatDate(error.timestamp)}
              </p>
              {error.suggested_fix && (
                <p className="mt-2 text-sm text-muted-foreground">Suggested fix: {error.suggested_fix}</p>
              )}
            </div>
          ))
        )}
      </CardContent>
    </Card>
  );
}

function MetricsPanel({
  debug,
  showTokens,
  showCost,
}: {
  debug: {
    model_observability: {
      provider: string | null;
      model: string | null;
      latency_ms: number | null;
      input_tokens: number | null;
      output_tokens: number | null;
      total_tokens: number | null;
      estimated_cost_usd: number | null;
      context_window_used: number | null;
    };
    trace: { confidence_score: number | null; evidence_strength_score: number | null };
  };
  showTokens: boolean;
  showCost: boolean;
}) {
  const model = debug.model_observability;
  return (
    <Card hoverable>
      <CardHeader>
        <CardTitle>Model Observability</CardTitle>
      </CardHeader>
      <CardContent className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        <MiniStat label="Provider" value={model.provider ?? "—"} />
        <MiniStat label="Model" value={model.model ?? "—"} />
        <MiniStat label="Latency" value={model.latency_ms != null ? formatDuration(model.latency_ms) : "—"} />
        {showTokens && (
          <>
            <MiniStat label="Input Tokens" value={model.input_tokens?.toLocaleString() ?? "—"} />
            <MiniStat label="Output Tokens" value={model.output_tokens?.toLocaleString() ?? "—"} />
            <MiniStat label="Total Tokens" value={model.total_tokens?.toLocaleString() ?? "—"} />
          </>
        )}
        {showCost && (
          <MiniStat label="Estimated Cost" value={formatUsd(model.estimated_cost_usd)} />
        )}
        <MiniStat
          label="Confidence"
          value={debug.trace.confidence_score != null ? `${Math.round(debug.trace.confidence_score * 100)}%` : "—"}
        />
        <MiniStat
          label="Evidence Strength"
          value={
            debug.trace.evidence_strength_score != null
              ? `${Math.round(debug.trace.evidence_strength_score * 100)}%`
              : "—"
          }
        />
      </CardContent>
    </Card>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <Card hoverable>
      <CardContent className="p-4">
        <p className="text-xs uppercase tracking-[0.12em] text-muted-foreground">{label}</p>
        <p className="mt-2 text-2xl font-semibold text-foreground">{value}</p>
      </CardContent>
    </Card>
  );
}

function MiniStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-[var(--radius-md)] border border-border/50 bg-muted/20 p-3">
      <p className="text-xs uppercase tracking-[0.12em] text-muted-foreground">{label}</p>
      <p className="mt-1 text-sm font-medium text-foreground">{value}</p>
    </div>
  );
}

function StageStatus({ status }: { status: string }) {
  const tone =
    status === "completed" ? "bg-emerald-500" : status === "failed" ? "bg-destructive" : "bg-amber-500";
  return <span className={`relative z-10 mt-1.5 h-3 w-3 shrink-0 rounded-full ${tone}`} />;
}

function stageTone(status: string): "success" | "warning" | "error" | "pending" {
  if (status === "completed") return "success";
  if (status === "failed") return "error";
  if (status === "running") return "pending";
  return "warning";
}
