import {
  Activity,
  Bot,
  Download,
  FileText,
  Search,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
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
  useAnalyticsOverview,
  useDocumentAnalytics,
  useExportProjectAnalytics,
  useModelAnalytics,
  useProjectAnalytics,
  useTimelineAnalytics,
  useUserAnalytics,
} from "@/features/analytics/hooks";
import { useProject } from "@/features/projects/hooks";
import { getErrorMessage } from "@/lib/api-client";
import { formatDate } from "@/lib/utils";
import type { AnalyticsCategoryValue, DocumentAnalyticsItem } from "@/types/analytics";

const CHART_COLORS = ["#4f46e5", "#14b8a6", "#f59e0b", "#ef4444", "#6366f1", "#22c55e"];

type DocumentSort = "mostUsed" | "mostReliable" | "newest" | "mostReferenced";

export function AIAnalyticsPage() {
  const { id: projectId = "" } = useParams();
  const [documentSort, setDocumentSort] = useState<DocumentSort>("mostUsed");

  const projectQuery = useProject(projectId);
  const overviewQuery = useAnalyticsOverview(projectId);
  const projectAnalyticsQuery = useProjectAnalytics(projectId);
  const documentAnalyticsQuery = useDocumentAnalytics(projectId);
  const userAnalyticsQuery = useUserAnalytics(projectId);
  const modelAnalyticsQuery = useModelAnalytics(projectId);
  const timelineQuery = useTimelineAnalytics(projectId);
  const exportMutation = useExportProjectAnalytics(projectId);

  const sortedDocuments = useMemo(() => {
    const docs = [...(documentAnalyticsQuery.data?.documents ?? [])];
    switch (documentSort) {
      case "mostReliable":
        return docs.sort((a, b) => b.trust_score - a.trust_score);
      case "mostReferenced":
        return docs.sort((a, b) => b.times_cited - a.times_cited);
      case "newest":
        return docs.sort((a, b) => (b.last_used_at ?? "").localeCompare(a.last_used_at ?? ""));
      case "mostUsed":
      default:
        return docs.sort((a, b) => b.times_retrieved - a.times_retrieved);
    }
  }, [documentAnalyticsQuery.data?.documents, documentSort]);

  async function handleExport(format: "csv" | "json" | "pdf") {
    const blob = await exportMutation.mutateAsync(format);
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `analytics-${projectId}.${format}`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  if (projectQuery.isLoading) {
    return <p className="text-sm text-muted-foreground">Loading analytics...</p>;
  }
  if (projectQuery.error || !projectQuery.data) {
    return <p className="text-destructive">{getErrorMessage(projectQuery.error)}</p>;
  }

  const project = projectQuery.data;
  const overview = overviewQuery.data;
  const projectAnalytics = projectAnalyticsQuery.data;
  const userAnalytics = userAnalyticsQuery.data;
  const modelAnalytics = modelAnalyticsQuery.data;
  const timeline = timelineQuery.data;

  return (
    <div className="space-y-6">
      <PageHeader
        backHref={`/projects/${projectId}`}
        backLabel="← Back to project"
        title="AI Analytics"
        description={`AI performance, project growth, document usage, and overall health for ${project.name}.`}
        actions={
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" onClick={() => void handleExport("csv")}>
              <Download className="mr-1 h-4 w-4" />
              CSV
            </Button>
            <Button variant="outline" size="sm" onClick={() => void handleExport("json")}>
              <Download className="mr-1 h-4 w-4" />
              JSON
            </Button>
            <Button variant="outline" size="sm" onClick={() => void handleExport("pdf")}>
              <Download className="mr-1 h-4 w-4" />
              PDF
            </Button>
          </div>
        }
      />

      {(overviewQuery.error ||
        projectAnalyticsQuery.error ||
        documentAnalyticsQuery.error ||
        userAnalyticsQuery.error ||
        modelAnalyticsQuery.error ||
        timelineQuery.error) && (
        <p className="text-destructive">
          {getErrorMessage(
            overviewQuery.error ??
              projectAnalyticsQuery.error ??
              documentAnalyticsQuery.error ??
              userAnalyticsQuery.error ??
              modelAnalyticsQuery.error ??
              timelineQuery.error
          )}
        </p>
      )}

      {overview && (
        <>
          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard label="AI Questions" value={overview.total_ai_questions} icon={Bot} />
            <MetricCard label="AI Responses" value={overview.total_ai_responses} icon={Sparkles} />
            <MetricCard
              label="Avg Confidence"
              value={formatPercent(overview.average_confidence)}
              icon={ShieldCheck}
            />
            <MetricCard
              label="Avg Evidence"
              value={formatPercent(overview.average_evidence_strength)}
              icon={TrendingUp}
            />
            <MetricCard
              label="Avg Citation Coverage"
              value={formatPercent(overview.average_citation_coverage)}
              icon={FileText}
            />
            <MetricCard
              label="Avg Retrieval Similarity"
              value={formatPercent(overview.average_retrieval_similarity)}
              icon={Search}
            />
            <MetricCard
              label="Total Tokens"
              value={overview.total_tokens_used.toLocaleString()}
              icon={Activity}
            />
            <MetricCard
              label="Estimated Cost"
              value={formatCurrency(overview.estimated_total_cost_usd)}
              icon={Bot}
            />
          </section>

          <section className="grid gap-6 xl:grid-cols-2">
            <ChartCard title="Daily AI Usage">
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={overview.daily_ai_usage}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="date" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill={CHART_COLORS[0]} radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Token Usage Trend">
              <ResponsiveContainer width="100%" height={260}>
                <AreaChart data={overview.token_usage_trend}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Area
                    type="monotone"
                    dataKey="value"
                    stroke={CHART_COLORS[1]}
                    fill={CHART_COLORS[1]}
                    fillOpacity={0.18}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Confidence Trend">
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={overview.confidence_trend}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="date" />
                  <YAxis domain={[0, 1]} />
                  <Tooltip formatter={(value) => `${Math.round(Number(value ?? 0) * 100)}%`} />
                  <Line type="monotone" dataKey="value" stroke={CHART_COLORS[2]} strokeWidth={3} />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Latency Trend">
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={overview.latency_trend}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip formatter={(value) => `${Math.round(Number(value ?? 0))} ms`} />
                  <Line type="monotone" dataKey="value" stroke={CHART_COLORS[3]} strokeWidth={3} />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>
          </section>

          <section className="grid gap-6 xl:grid-cols-[1.3fr_1fr]">
            <ChartCard title="Most Used Documents">
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={overview.most_used_documents} layout="vertical" margin={{ left: 24 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" allowDecimals={false} />
                  <YAxis type="category" dataKey="label" width={160} />
                  <Tooltip />
                  <Bar dataKey="value" fill={CHART_COLORS[4]} radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Provider Distribution">
              <ResponsiveContainer width="100%" height={280}>
                <PieChart>
                  <Pie
                    data={modelAnalytics?.provider_distribution ?? []}
                    dataKey="value"
                    nameKey="label"
                    outerRadius={92}
                    innerRadius={48}
                  >
                    {(modelAnalytics?.provider_distribution ?? []).map((entry, index) => (
                      <Cell key={entry.label} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </ChartCard>
          </section>

          <section className="grid gap-6 xl:grid-cols-2">
            <Card hoverable>
              <CardHeader>
                <CardTitle>Project Health</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {projectAnalytics ? (
                  <>
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <p className="text-4xl font-semibold text-foreground">
                          {projectAnalytics.health.score}%
                        </p>
                        <p className="text-sm text-muted-foreground">Overall health score</p>
                      </div>
                      <StatusChip status={healthTone(projectAnalytics.health.label)}>
                        {projectAnalytics.health.label}
                      </StatusChip>
                    </div>
                    <div className="grid gap-3 sm:grid-cols-2">
                      <MiniStat label="Indexed" value={String(projectAnalytics.health.documents_indexed)} />
                      <MiniStat label="OCR Success" value={`${projectAnalytics.health.ocr_success_rate}%`} />
                      <MiniStat
                        label="Embedding Success"
                        value={`${projectAnalytics.health.embedding_success_rate}%`}
                      />
                      <MiniStat
                        label="Metadata Complete"
                        value={`${projectAnalytics.health.metadata_completeness_rate}%`}
                      />
                    </div>
                    <div className="space-y-2">
                      {projectAnalytics.health.recommendations.length ? (
                        projectAnalytics.health.recommendations.map((item) => (
                          <div
                            key={item}
                            className="rounded-[var(--radius-md)] border border-border/50 bg-muted/30 px-3 py-2 text-sm text-muted-foreground"
                          >
                            {item}
                          </div>
                        ))
                      ) : (
                        <p className="text-sm text-muted-foreground">No health recommendations right now.</p>
                      )}
                    </div>
                  </>
                ) : (
                  <p className="text-sm text-muted-foreground">Loading project health…</p>
                )}
              </CardContent>
            </Card>

            <Card hoverable>
              <CardHeader>
                <CardTitle>User Insights</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {userAnalytics ? (
                  <>
                    <div className="grid gap-3 sm:grid-cols-2">
                      <MiniStat
                        label="Most Active Day"
                        value={userAnalytics.insights.most_active_day ?? "—"}
                      />
                      <MiniStat
                        label="Favorite AI Tool"
                        value={userAnalytics.insights.favorite_ai_tool ?? "—"}
                      />
                      <MiniStat
                        label="Most Used Search Query"
                        value={userAnalytics.insights.most_used_search_query ?? "—"}
                      />
                      <MiniStat
                        label="Avg Chat Length"
                        value={formatNumber(userAnalytics.insights.average_chat_length)}
                      />
                      <MiniStat
                        label="Avg Tokens / Conversation"
                        value={formatNumber(userAnalytics.insights.average_tokens_per_conversation)}
                      />
                      <MiniStat
                        label="Most Active Project"
                        value={userAnalytics.insights.most_active_project ?? "—"}
                      />
                    </div>
                    <div className="space-y-2">
                      {userAnalytics.insights.recent_activity.map((item) => (
                        <div
                          key={item.id}
                          className="rounded-[var(--radius-md)] border border-border/50 bg-muted/20 px-3 py-2"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <p className="text-sm font-medium text-foreground">{item.title}</p>
                            <Badge variant="outline">{item.type}</Badge>
                          </div>
                          <p className="mt-1 text-xs text-muted-foreground">
                            {formatDate(item.created_at)}
                          </p>
                        </div>
                      ))}
                    </div>
                  </>
                ) : (
                  <p className="text-sm text-muted-foreground">Loading user insights…</p>
                )}
              </CardContent>
            </Card>
          </section>

          <section className="grid gap-6 xl:grid-cols-[1.25fr_1fr]">
            <Card hoverable>
              <CardHeader>
                <CardTitle>Document Analytics</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex flex-wrap gap-2">
                  <SortButton label="Most Used" active={documentSort === "mostUsed"} onClick={() => setDocumentSort("mostUsed")} />
                  <SortButton label="Most Reliable" active={documentSort === "mostReliable"} onClick={() => setDocumentSort("mostReliable")} />
                  <SortButton label="Newest" active={documentSort === "newest"} onClick={() => setDocumentSort("newest")} />
                  <SortButton label="Most Referenced" active={documentSort === "mostReferenced"} onClick={() => setDocumentSort("mostReferenced")} />
                </div>
                {sortedDocuments.length === 0 ? (
                  <EmptyState
                    title="No document analytics yet"
                    description="Upload and query documents to populate analytics."
                    className="min-h-[220px]"
                  />
                ) : (
                  <div className="space-y-3">
                    {sortedDocuments.map((doc) => (
                      <DocumentRow key={doc.document_id} projectId={projectId} doc={doc} />
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card hoverable>
              <CardHeader>
                <CardTitle>Model Analytics</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {modelAnalytics ? (
                  <>
                    <MiniStat label="Most Used Model" value={modelAnalytics.most_used_model ?? "—"} />
                    {modelAnalytics.models.map((model) => (
                      <div
                        key={`${model.provider}-${model.model}`}
                        className="rounded-[var(--radius-md)] border border-border/50 bg-muted/20 p-3"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="text-sm font-medium text-foreground">
                              {model.provider} / {model.model}
                            </p>
                            <p className="mt-1 text-xs text-muted-foreground">
                              {model.usage_count} responses
                            </p>
                          </div>
                          <Badge variant="outline">
                            {formatCurrency(model.average_cost_usd ?? 0)}
                          </Badge>
                        </div>
                        <div className="mt-3 grid gap-2 sm:grid-cols-2">
                          <MiniStat label="Avg Tokens" value={formatNumber(model.average_tokens)} />
                          <MiniStat label="Avg Latency" value={formatMilliseconds(model.average_latency_ms)} />
                        </div>
                      </div>
                    ))}
                  </>
                ) : (
                  <p className="text-sm text-muted-foreground">Loading model analytics…</p>
                )}
              </CardContent>
            </Card>
          </section>

          <section className="grid gap-6 xl:grid-cols-[1fr_1.2fr]">
            <Card hoverable>
              <CardHeader>
                <CardTitle>Search Analytics</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {projectAnalytics ? (
                  <>
                    <div className="grid gap-3 sm:grid-cols-2">
                      <MiniStat
                        label="Avg Retrieval Score"
                        value={formatPercent(projectAnalytics.search_analytics.average_retrieval_score)}
                      />
                      <MiniStat
                        label="Avg Matching Documents"
                        value={formatNumber(projectAnalytics.search_analytics.average_matching_documents)}
                      />
                    </div>
                    <CategoryList
                      title="Most Common Queries"
                      items={projectAnalytics.search_analytics.most_common_queries}
                    />
                    <CategoryList
                      title="Recent Queries"
                      items={projectAnalytics.search_analytics.recent_queries.map((label) => ({
                        label,
                        value: 1,
                      }))}
                      compactValues
                    />
                  </>
                ) : (
                  <p className="text-sm text-muted-foreground">Loading search analytics…</p>
                )}
              </CardContent>
            </Card>

            <Card hoverable>
              <CardHeader>
                <CardTitle>Project Timeline</CardTitle>
              </CardHeader>
              <CardContent>
                {timeline?.events.length ? (
                  <div className="max-h-[420px] space-y-0 overflow-y-auto pr-2">
                    {timeline.events.map((event, index) => (
                      <div key={event.id} className="relative flex gap-4 pb-5 last:pb-0">
                        {index < timeline.events.length - 1 && (
                          <span
                            aria-hidden
                            className="absolute left-[7px] top-4 h-[calc(100%-0.25rem)] w-px bg-border"
                          />
                        )}
                        <span className="relative z-10 mt-1.5 h-3.5 w-3.5 shrink-0 rounded-full border-2 border-accent bg-background" />
                        <div className="min-w-0 flex-1 rounded-[var(--radius-md)] border border-border/50 bg-muted/20 px-3 py-2">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <p className="text-sm font-medium text-foreground">{event.title}</p>
                            <Badge variant="outline">{event.kind}</Badge>
                          </div>
                          {event.description && (
                            <p className="mt-1 text-xs text-muted-foreground">{event.description}</p>
                          )}
                          <p className="mt-2 text-xs text-muted-foreground">
                            {formatDate(event.created_at)}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">No timeline events yet.</p>
                )}
              </CardContent>
            </Card>
          </section>
        </>
      )}
    </div>
  );
}

function MetricCard({
  label,
  value,
  icon: Icon,
}: {
  label: string;
  value: string | number;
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

function ChartCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Card hoverable>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>{children}</CardContent>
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

function CategoryList({
  title,
  items,
  compactValues = false,
}: {
  title: string;
  items: AnalyticsCategoryValue[];
  compactValues?: boolean;
}) {
  if (!items.length) return null;
  return (
    <div>
      <p className="mb-2 text-sm font-medium text-foreground">{title}</p>
      <div className="space-y-2">
        {items.slice(0, 8).map((item) => (
          <div
            key={`${title}-${item.label}`}
            className="flex items-center justify-between gap-3 rounded-[var(--radius-md)] border border-border/50 bg-muted/20 px-3 py-2"
          >
            <span className="text-sm text-foreground">{item.label}</span>
            {!compactValues && <Badge variant="outline">{item.value}</Badge>}
          </div>
        ))}
      </div>
    </div>
  );
}

function DocumentRow({ doc, projectId }: { doc: DocumentAnalyticsItem; projectId: string }) {
  return (
    <div className="rounded-[var(--radius-lg)] border border-border/50 bg-white/65 p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <Link
            to={`/projects/${projectId}/documents/${doc.document_id}`}
            className="text-sm font-semibold text-foreground hover:underline"
          >
            {doc.document_title}
          </Link>
          <p className="mt-1 text-xs text-muted-foreground">
            Retrieved {doc.times_retrieved} times · Cited {doc.times_cited} times · Last used{" "}
            {doc.last_used_at ? formatDate(doc.last_used_at) : "—"}
          </p>
        </div>
        <StatusChip status={doc.trust_score >= 80 ? "success" : doc.trust_score >= 60 ? "warning" : "error"}>
          Trust {doc.trust_score}%
        </StatusChip>
      </div>
      <div className="mt-3 grid gap-2 sm:grid-cols-3 lg:grid-cols-6">
        <MiniStat label="Similarity" value={formatPercent(doc.average_similarity)} />
        <MiniStat label="Confidence" value={formatPercent(doc.average_confidence)} />
        <MiniStat label="OCR" value={doc.ocr_quality} />
        <MiniStat label="Metadata" value={doc.metadata_quality} />
        <MiniStat label="Embedding" value={doc.embedding_status} />
        <MiniStat label="Reading" value={doc.reading_status} />
      </div>
    </div>
  );
}

function SortButton({
  label,
  active,
  onClick,
}: {
  label: string;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <Button variant={active ? "default" : "outline"} size="sm" onClick={onClick}>
      {label}
    </Button>
  );
}

function formatPercent(value: number | null | undefined): string {
  if (value == null) return "—";
  const normalized = value <= 1 ? value * 100 : value;
  return `${Math.round(normalized)}%`;
}

function formatCurrency(value: number | null | undefined): string {
  if (value == null) return "—";
  if (value < 0.01) return `$${value.toFixed(4)}`;
  return `$${value.toFixed(2)}`;
}

function formatMilliseconds(value: number | null | undefined): string {
  if (value == null) return "—";
  return `${Math.round(value)} ms`;
}

function formatNumber(value: number | null | undefined): string {
  if (value == null) return "—";
  return value.toFixed(1);
}

function healthTone(label: string): "success" | "warning" | "error" | "pending" {
  if (label === "Excellent") return "success";
  if (label === "Good") return "pending";
  if (label === "Fair") return "warning";
  return "error";
}
