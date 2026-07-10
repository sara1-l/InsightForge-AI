import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useDocuments } from "@/features/documents/hooks";
import {
  useAnalyzeProject,
  useCompareDocuments,
  useExportReport,
  useProjectIntelligence,
} from "@/features/intelligence/hooks";
import { useProject } from "@/features/projects/hooks";
import { getErrorMessage } from "@/lib/api-client";
import type {
  ComparisonResult,
  EvidenceCitation,
  ProjectIntelligenceSnapshot,
  TrendItem,
} from "@/types/intelligence";

export function ProjectInsightsPage() {
  const { id: projectId = "" } = useParams();
  const { data: project } = useProject(projectId);
  const { data: documents } = useDocuments(projectId);
  const intelligenceQuery = useProjectIntelligence(projectId);
  const analyze = useAnalyzeProject(projectId);
  const compare = useCompareDocuments(projectId);
  const exportReport = useExportReport(projectId);

  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [comparison, setComparison] = useState<ComparisonResult | null>(null);

  const completedDocs = documents?.items.filter((d) => d.status === "completed") ?? [];
  const snapshot = intelligenceQuery.data?.snapshot;
  const status = intelligenceQuery.data?.status;

  function toggleDoc(id: string) {
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  async function handleCompare() {
    if (selectedDocIds.length < 2) return;
    const result = await compare.mutateAsync(selectedDocIds);
    setComparison(result);
  }

  async function handleExport(format: "pdf" | "docx") {
    const blob = await exportReport.mutateAsync(format);
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${project?.name ?? "project"}_report.${format}`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-6">
      <div>
        <Link
          to={`/projects/${projectId}`}
          className="text-sm text-[var(--color-primary)] hover:underline"
        >
          ← Back to project
        </Link>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-3xl font-bold">Project Insights</h1>
            <p className="text-[var(--color-muted-foreground)]">
              {project?.name} — multi-document research intelligence
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              onClick={() => analyze.mutate(true)}
              disabled={analyze.isPending || status === "processing"}
            >
              {analyze.isPending || status === "processing" ? "Analyzing..." : "Analyze Project"}
            </Button>
            <Button variant="outline" onClick={() => handleExport("pdf")} disabled={exportReport.isPending}>
              Export PDF
            </Button>
            <Button variant="outline" onClick={() => handleExport("docx")} disabled={exportReport.isPending}>
              Export DOCX
            </Button>
          </div>
        </div>
      </div>

      {intelligenceQuery.error && (
        <p className="text-[var(--color-destructive)]">{getErrorMessage(intelligenceQuery.error)}</p>
      )}
      {analyze.error && (
        <p className="text-[var(--color-destructive)]">{getErrorMessage(analyze.error)}</p>
      )}

      {status === "processing" && (
        <p className="text-sm text-[var(--color-muted-foreground)]">
          Synthesizing knowledge across {completedDocs.length} documents...
        </p>
      )}

      {!snapshot && status !== "processing" && (
        <Card hoverable>
          <CardContent className="pt-6">
            <p className="text-[var(--color-muted-foreground)]">
              Upload multiple documents and click Analyze Project to generate cross-document insights.
            </p>
          </CardContent>
        </Card>
      )}

      {snapshot && (
        <>
          <DashboardGrid snapshot={snapshot} />

          <Card hoverable>
            <CardHeader>
              <CardTitle>Compare Documents</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap gap-2">
                {completedDocs.map((doc) => (
                  <Button
                    key={doc.id}
                    variant={selectedDocIds.includes(doc.id) ? "default" : "outline"}
                    size="sm"
                    onClick={() => toggleDoc(doc.id)}
                  >
                    {doc.title}
                  </Button>
                ))}
              </div>
              <Button
                onClick={handleCompare}
                disabled={selectedDocIds.length < 2 || compare.isPending}
              >
                {compare.isPending ? "Comparing..." : "Compare Selected"}
              </Button>
              {compare.error && (
                <p className="text-sm text-[var(--color-destructive)]">
                  {getErrorMessage(compare.error)}
                </p>
              )}
              {comparison && <ComparisonTable result={comparison} />}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

function DashboardGrid({ snapshot }: { snapshot: ProjectIntelligenceSnapshot }) {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {snapshot.synthesis && (
        <Card hoverable className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Project Summary</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Section title="Executive Summary" content={snapshot.synthesis.executive_summary} />
            <BulletSection title="Key Findings" items={snapshot.synthesis.key_findings} />
            <BulletSection title="Consensus" items={snapshot.synthesis.consensus} />
            {snapshot.synthesis.disagreements.length > 0 && (
              <BulletSection title="Disagreements" items={snapshot.synthesis.disagreements} highlight />
            )}
            <Section title="Overall Conclusion" content={snapshot.synthesis.overall_conclusion} />
            <CitationsList citations={snapshot.synthesis.citations} />
          </CardContent>
        </Card>
      )}

      {snapshot.trends && (
        <Card hoverable>
          <CardHeader>
            <CardTitle>Research Trends</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <TrendChart title="Common Topics" items={snapshot.trends.common_topics} />
            <TrendChart title="Algorithms" items={snapshot.trends.algorithms} />
            <TrendChart title="Technologies" items={snapshot.trends.technologies} />
          </CardContent>
        </Card>
      )}

      <Card hoverable>
        <CardHeader>
          <CardTitle>Important Technologies & Algorithms</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <TrendChart title="Top Technologies" items={snapshot.top_technologies} />
          <TrendChart title="Top Algorithms" items={snapshot.top_algorithms} />
          <TrendChart title="Most Referenced Concepts" items={snapshot.top_concepts} />
        </CardContent>
      </Card>

      {snapshot.gaps && (
        <Card hoverable>
          <CardHeader>
            <CardTitle>Research Gaps</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <GapList title="Missing Topics" gaps={snapshot.gaps.missing_topics} />
            <GapList title="Weakly Studied" gaps={snapshot.gaps.weakly_studied_areas} />
            <GapList title="Contradictions" gaps={snapshot.gaps.contradictory_findings} highlight />
            <GapList title="Future Opportunities" gaps={snapshot.gaps.future_opportunities} />
          </CardContent>
        </Card>
      )}

      {snapshot.recommendations && (
        <Card hoverable>
          <CardHeader>
            <CardTitle>Recommendations</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <RecList title="Future Research" items={snapshot.recommendations.future_research_directions} />
            <RecList title="Suggested Experiments" items={snapshot.recommendations.suggested_experiments} />
            <RecList title="Learning Roadmap" items={snapshot.recommendations.learning_roadmap} />
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function TrendChart({ title, items }: { title: string; items: TrendItem[] }) {
  if (!items.length) return null;
  const max = Math.max(...items.map((i) => i.count), 1);
  return (
    <div>
      <p className="mb-2 text-sm font-medium">{title}</p>
      <div className="space-y-2">
        {items.slice(0, 6).map((item) => (
          <div key={item.name}>
            <div className="flex justify-between text-xs">
              <span>{item.name}</span>
              <span className="text-[var(--color-muted-foreground)]">{item.count}</span>
            </div>
            <div className="mt-1 h-2 rounded-full bg-[var(--color-muted)]">
              <div
                className="h-2 rounded-full bg-[var(--color-primary)]"
                style={{ width: `${(item.count / max) * 100}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function ComparisonTable({ result }: { result: ComparisonResult }) {
  const docTitles = result.documents.map((d) => d.document_title);
  return (
    <div className="space-y-4">
      {result.differences.length > 0 && (
        <div className="rounded-md border border-yellow-300 bg-yellow-50 p-3 text-sm dark:border-yellow-800 dark:bg-yellow-950">
          <p className="font-medium">Key Differences</p>
          <ul className="mt-1 list-inside list-disc">
            {result.differences.map((d) => (
              <li key={d}>{d}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="overflow-x-auto rounded-md border border-[var(--color-border)]">
        <table className="min-w-full text-sm">
          <thead className="bg-[var(--color-muted)]">
            <tr>
              <th className="px-3 py-2 text-left font-medium">Field</th>
              {docTitles.map((title) => (
                <th key={title} className="px-3 py-2 text-left font-medium">
                  {title}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {result.rows.map((row) => (
              <tr key={row.field} className="border-t border-[var(--color-border)]">
                <td className="px-3 py-2 font-medium">{row.field}</td>
                {docTitles.map((title) => (
                  <td key={title} className="px-3 py-2 align-top">
                    {row.values[title] ?? "—"}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <CitationsList citations={result.citations} />
    </div>
  );
}

function Section({ title, content }: { title: string; content: string }) {
  return (
    <div>
      <p className="text-xs uppercase text-[var(--color-muted-foreground)]">{title}</p>
      <p className="mt-1 text-sm">{content}</p>
    </div>
  );
}

function BulletSection({
  title,
  items,
  highlight = false,
}: {
  title: string;
  items: string[];
  highlight?: boolean;
}) {
  if (!items.length) return null;
  return (
    <div>
      <p className="text-xs uppercase text-[var(--color-muted-foreground)]">{title}</p>
      <ul className={`mt-1 list-inside list-disc text-sm ${highlight ? "text-yellow-700 dark:text-yellow-300" : ""}`}>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function GapList({
  title,
  gaps,
  highlight = false,
}: {
  title: string;
  gaps: { topic: string; description: string; evidence: EvidenceCitation[] }[];
  highlight?: boolean;
}) {
  if (!gaps.length) return null;
  return (
    <div>
      <p className="text-sm font-medium">{title}</p>
      <div className="mt-2 space-y-2">
        {gaps.map((gap) => (
          <div
            key={gap.topic}
            className={`rounded-md border p-3 text-sm ${highlight ? "border-yellow-400" : "border-[var(--color-border)]"}`}
          >
            <p className="font-medium">{gap.topic}</p>
            <p className="text-[var(--color-muted-foreground)]">{gap.description}</p>
            {gap.evidence.length > 0 && (
              <p className="mt-1 text-xs text-[var(--color-muted-foreground)]">
                Source: {gap.evidence.map((e) => e.document_title).join(", ")}
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function RecList({
  title,
  items,
}: {
  title: string;
  items: { title: string; description: string; rationale: string; evidence: EvidenceCitation[] }[];
}) {
  if (!items.length) return null;
  return (
    <div>
      <p className="text-sm font-medium">{title}</p>
      <div className="mt-2 space-y-2">
        {items.map((rec) => (
          <div key={rec.title} className="rounded-md border border-[var(--color-border)] p-3 text-sm">
            <p className="font-medium">{rec.title}</p>
            <p>{rec.description}</p>
            <p className="mt-1 text-xs text-[var(--color-muted-foreground)]">{rec.rationale}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function CitationsList({ citations }: { citations: EvidenceCitation[] }) {
  if (!citations.length) return null;
  return (
    <div className="border-t border-[var(--color-border)] pt-3">
      <p className="text-xs font-medium uppercase text-[var(--color-muted-foreground)]">Evidence</p>
      <div className="mt-2 space-y-2">
        {citations.slice(0, 5).map((c, i) => (
          <div key={`${c.document_id}-${i}`} className="rounded-md bg-[var(--color-muted)] p-2 text-xs">
            <p className="font-medium">
              {c.document_title}
              {c.chunk_index != null && ` · Chunk ${c.chunk_index + 1}`}
              {c.similarity_score != null && ` · ${(c.similarity_score * 100).toFixed(0)}%`}
            </p>
            <p className="text-[var(--color-muted-foreground)]">{c.excerpt}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
