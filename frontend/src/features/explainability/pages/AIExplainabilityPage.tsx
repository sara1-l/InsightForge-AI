import { Activity, BarChart3, FileText, ShieldCheck } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle, EmptyState, PageHeader, PageLoadingSkeleton, StatusChip } from "@/design-system";
import { useProject } from "@/features/projects/hooks";
import { getErrorMessage } from "@/lib/api-client";
import { formatDate } from "@/lib/utils";
import { useProjectExplainabilityOverview, useProjectTraces } from "../hooks";
import { EvidenceStrengthBadge } from "../components/EvidenceStrengthBadge";
import { formatDuration, formatModelLabel, formatUsd, getConfidenceLevel, toPercent } from "../trustUtils";

export function AIExplainabilityPage() {
  const { id = "" } = useParams();
  const projectQuery = useProject(id);
  const overviewQuery = useProjectExplainabilityOverview(id);
  const tracesQuery = useProjectTraces(id, 20);

  if (projectQuery.isLoading) return <PageLoadingSkeleton rows={4} />;
  if (projectQuery.error || !projectQuery.data) {
    return <p className="text-destructive">{getErrorMessage(projectQuery.error)}</p>;
  }

  const project = projectQuery.data;
  const overview = overviewQuery.data;
  const traces = tracesQuery.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        backHref={`/projects/${id}`}
        backLabel="← Back to project"
        title="AI Explainability"
        description={`Trust traces, confidence history, and evidence quality for ${project.name}.`}
      />

      {(overviewQuery.isLoading || tracesQuery.isLoading) && (
        <p className="text-sm text-muted-foreground">Loading explainability data...</p>
      )}
      {(overviewQuery.error || tracesQuery.error) && (
        <p className="text-destructive">
          {getErrorMessage(overviewQuery.error ?? tracesQuery.error)}
        </p>
      )}

      {overview && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <OverviewMetric label="Latest traces" value={String(overview.trace_count)} icon={Activity} />
            <OverviewMetric
              label="Avg confidence"
              value={
                toPercent(overview.average_confidence_score) != null
                  ? `${toPercent(overview.average_confidence_score)}%`
                  : "—"
              }
              icon={ShieldCheck}
            />
            <OverviewMetric
              label="Avg evidence"
              value={
                toPercent(overview.average_evidence_strength_score) != null
                  ? `${toPercent(overview.average_evidence_strength_score)}%`
                  : "—"
              }
              icon={BarChart3}
            />
            <OverviewMetric
              label="Avg latency"
              value={formatDuration(overview.average_latency_ms)}
              icon={Activity}
            />
            <OverviewMetric
              label="Avg cost"
              value={formatUsd(overview.average_cost_usd)}
              icon={FileText}
            />
          </div>

          <div className="grid gap-6 xl:grid-cols-[1.5fr_1fr]">
            <Card hoverable>
              <CardHeader>
                <CardTitle>Confidence history</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {!overview.confidence_history.length ? (
                  <EmptyState
                    title="No traces yet"
                    description="Chat with your documents to start collecting explainability traces."
                    className="min-h-[180px]"
                  />
                ) : (
                  overview.confidence_history.map((point) => {
                    const confidence = getConfidenceLevel(point.confidence_score);
                    const coverage = toPercent(point.citation_coverage_score);
                    return (
                      <div
                        key={point.trace_id}
                        className="rounded-[var(--radius-lg)] border border-border/50 bg-white/65 p-3"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div>
                            <p className="text-sm font-medium text-foreground">
                              Trace {point.trace_id.slice(0, 8)}
                            </p>
                            <p className="text-xs text-muted-foreground">
                              {formatDate(point.created_at)}
                            </p>
                          </div>
                          <div className="flex items-center gap-2">
                            <StatusChip status={confidence.tone}>{confidence.label}</StatusChip>
                            <span className="text-sm font-semibold text-foreground">
                              {confidence.percent != null ? `${confidence.percent}%` : "—"}
                            </span>
                          </div>
                        </div>
                        <div className="mt-3 h-2 overflow-hidden rounded-full bg-muted">
                          <div
                            className="h-full rounded-full bg-secondary"
                            style={{ width: `${confidence.percent ?? 0}%` }}
                          />
                        </div>
                        <p className="mt-2 text-xs text-muted-foreground">
                          Evidence {toPercent(point.evidence_strength_score) ?? "—"}% · Citation
                          coverage {coverage ?? "—"}%
                        </p>
                      </div>
                    );
                  })
                )}
              </CardContent>
            </Card>

            <Card hoverable>
              <CardHeader>
                <CardTitle>Most cited documents</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {!overview.most_cited_documents.length ? (
                  <p className="text-sm text-muted-foreground">No citation data yet.</p>
                ) : (
                  overview.most_cited_documents.map((doc) => (
                    <div
                      key={doc.document_id}
                      className="rounded-[var(--radius-lg)] border border-border/50 bg-white/65 p-3"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <Link
                            to={`/projects/${id}/documents/${doc.document_id}`}
                            className="text-sm font-medium text-foreground hover:underline"
                          >
                            {doc.document_title}
                          </Link>
                          <p className="mt-1 text-xs text-muted-foreground">
                            {doc.citation_count} citations · similarity{" "}
                            {toPercent(doc.average_similarity_score) ?? "—"}%
                          </p>
                        </div>
                        <StatusChip status={getConfidenceLevel(doc.average_confidence_score).tone}>
                          {toPercent(doc.average_confidence_score) != null
                            ? `${toPercent(doc.average_confidence_score)}%`
                            : "—"}
                        </StatusChip>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          <Card hoverable>
            <CardHeader>
              <CardTitle>Recent AI responses</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {!traces.length ? (
                <p className="text-sm text-muted-foreground">No recent responses yet.</p>
              ) : (
                traces.map((trace) => (
                  <div
                    key={trace.id}
                    className="rounded-[var(--radius-lg)] border border-border/50 bg-white/65 p-4"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="space-y-1">
                        <p className="text-sm font-semibold text-foreground">{trace.question}</p>
                        <p className="line-clamp-2 text-sm text-muted-foreground">
                          {trace.final_answer}
                        </p>
                      </div>
                      <EvidenceStrengthBadge trace={trace} />
                    </div>
                    <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                      <StatusChip status={getConfidenceLevel(trace.confidence_score).tone}>
                        {toPercent(trace.confidence_score) != null
                          ? `${toPercent(trace.confidence_score)}% confidence`
                          : "Unknown confidence"}
                      </StatusChip>
                      <span>{trace.retrieval_chunks.length} chunks</span>
                      <span>{formatModelLabel(trace)}</span>
                      <span>{formatDuration(trace.total_ms)}</span>
                      <span>{formatDate(trace.created_at)}</span>
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

function OverviewMetric({
  label,
  value,
  icon: Icon,
}: {
  label: string;
  value: string;
  icon: typeof Activity;
}) {
  return (
    <Card hoverable>
      <CardContent className="flex items-center gap-3 p-4">
        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-accent/15 text-secondary">
          <Icon className="h-4 w-4" />
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.12em] text-muted-foreground">{label}</p>
          <p className="mt-1 text-lg font-semibold text-foreground">{value}</p>
        </div>
      </CardContent>
    </Card>
  );
}
