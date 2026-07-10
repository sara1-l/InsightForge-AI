import { useState, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  useDocumentInsights,
  useInsightAction,
  useRegenerateInsights,
} from "@/features/insights/hooks";
import { getErrorMessage } from "@/lib/api-client";
import type { ExtractedKnowledge, InsightAction, InsightActionResponse } from "@/types/knowledge";
import {
  DOCUMENT_TYPE_LABELS,
  SUMMARY_ACTIONS,
  UTILITY_ACTIONS,
} from "@/types/knowledge";

interface DocumentInsightsTabProps {
  projectId: string;
  documentId: string;
  isCompleted: boolean;
}

export function DocumentInsightsTab({
  projectId,
  documentId,
  isCompleted,
}: DocumentInsightsTabProps) {
  const insightsQuery = useDocumentInsights(projectId, documentId, isCompleted);
  const regenerate = useRegenerateInsights(projectId, documentId);
  const actionMutation = useInsightAction(projectId, documentId);
  const [actionResult, setActionResult] = useState<InsightActionResponse | null>(null);
  const [activeAction, setActiveAction] = useState<string | null>(null);

  if (!isCompleted) {
    return (
      <Card hoverable>
        <CardContent className="pt-6">
          <p className="text-[var(--color-muted-foreground)]">
            AI insights will be available after document processing completes.
          </p>
        </CardContent>
      </Card>
    );
  }

  if (insightsQuery.isLoading) {
    return <p>Loading AI insights...</p>;
  }

  if (insightsQuery.error && insightsQuery.failureCount >= 8) {
    return (
      <Card hoverable>
        <CardContent className="space-y-4 pt-6">
          <p className="text-[var(--color-destructive)]">{getErrorMessage(insightsQuery.error)}</p>
          <Button
            variant="outline"
            onClick={() => regenerate.mutate()}
            disabled={regenerate.isPending}
          >
            {regenerate.isPending ? "Extracting..." : "Extract Knowledge"}
          </Button>
        </CardContent>
      </Card>
    );
  }

  const insights = insightsQuery.data;
  if (!insights) {
    return <p className="text-[var(--color-muted-foreground)]">Preparing AI insights...</p>;
  }

  const knowledge = insights.knowledge;

  async function handleAction(action: string) {
    setActiveAction(action);
    try {
      const result = await actionMutation.mutateAsync(action as InsightAction);
      setActionResult(result);
    } catch {
      setActionResult(null);
    } finally {
      setActiveAction(null);
    }
  }

  function downloadJson() {
    if (!knowledge) return;
    const blob = new Blob([JSON.stringify(knowledge, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `insights-${documentId}.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold">AI Insights</h2>
          <p className="text-sm text-[var(--color-muted-foreground)]">
            Structured knowledge extracted from this document
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {knowledge && (
            <Button variant="outline" size="sm" onClick={downloadJson}>
              Download JSON
            </Button>
          )}
          <Button
            variant="outline"
            size="sm"
            onClick={() => regenerate.mutate()}
            disabled={regenerate.isPending || insights.status === "processing"}
          >
            {regenerate.isPending || insights.status === "processing"
              ? "Re-extracting..."
              : "Re-extract"}
          </Button>
        </div>
      </div>

      {insights.status === "processing" && (
        <p className="text-sm text-[var(--color-muted-foreground)]">
          AI is analyzing this document...
        </p>
      )}

      {insights.status === "failed" && (
        <Card hoverable className="border-[var(--color-destructive)]">
          <CardContent className="pt-6">
            <p className="text-[var(--color-destructive)]">
              {insights.error_message ?? "Knowledge extraction failed."}
            </p>
          </CardContent>
        </Card>
      )}

      {insights.confidence && (
        <ConfidenceBanner confidence={insights.confidence} low={insights.low_confidence} />
      )}

      {knowledge && (
        <div className="grid gap-4 lg:grid-cols-2">
          <InsightCard title="Overview" copyText={buildOverviewText(knowledge)}>
            <Field label="Main Topic" value={knowledge.main_topic} />
            <Field
              label="Document Type"
              value={DOCUMENT_TYPE_LABELS[knowledge.document_type]}
            />
            <ListField label="Objectives" items={knowledge.objectives} />
            <ListField label="Key Findings" items={knowledge.key_findings} />
          </InsightCard>

          <InsightCard title="Problem" copyText={knowledge.problem_statement ?? ""}>
            <Field label="Problem Statement" value={knowledge.problem_statement} />
          </InsightCard>

          <InsightCard title="Methodology" copyText={knowledge.methodology ?? ""}>
            <Field label="Approach" value={knowledge.methodology} />
            <Field label="Dataset" value={knowledge.dataset_used} />
            <ListField label="Algorithms" items={knowledge.algorithms_mentioned} />
          </InsightCard>

          <InsightCard title="Results" copyText={knowledge.results ?? ""}>
            <Field label="Summary" value={knowledge.results} />
            <NumbersList numbers={knowledge.important_numbers} />
          </InsightCard>

          <InsightCard title="Limitations" copyText={(knowledge.limitations ?? []).join("\n")}>
            <ListField label="Limitations" items={knowledge.limitations} />
          </InsightCard>

          <InsightCard title="Future Work" copyText={(knowledge.future_work ?? []).join("\n")}>
            <ListField label="Future Work" items={knowledge.future_work} />
          </InsightCard>

          <InsightCard
            title="Technologies"
            copyText={(knowledge.technologies_used ?? []).join(", ")}
          >
            <TagList items={knowledge.technologies_used} />
          </InsightCard>

          <InsightCard title="Keywords" copyText={(knowledge.keywords ?? []).join(", ")}>
            <TagList items={knowledge.keywords} />
          </InsightCard>

          <InsightCard
            title="Entities"
            copyText={(knowledge.named_entities ?? [])
              .map((entity) => `${entity.name} (${entity.type})`)
              .join("\n")}
            className="lg:col-span-2"
          >
            {!knowledge.named_entities?.length && (
              <p className="text-sm text-[var(--color-muted-foreground)]">No entities extracted.</p>
            )}
            <div className="flex flex-wrap gap-2">
              {knowledge.named_entities?.map((entity) => (
                <span
                  key={`${entity.name}-${entity.type}`}
                  className="rounded-full border border-[var(--color-border)] px-3 py-1 text-sm"
                >
                  {entity.name}
                  <span className="ml-1 text-[var(--color-muted-foreground)]">({entity.type})</span>
                </span>
              ))}
            </div>
          </InsightCard>

          {knowledge.type_specific && (
            <TypeSpecificCard typeSpecific={knowledge.type_specific} documentType={knowledge.document_type} />
          )}
        </div>
      )}

      <Card hoverable>
        <CardHeader>
          <CardTitle>Quick Actions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <ActionGroup
            title="Summaries"
            actions={SUMMARY_ACTIONS}
            activeAction={activeAction}
            isPending={actionMutation.isPending}
            onAction={handleAction}
          />
          <ActionGroup
            title="Study Utilities"
            actions={UTILITY_ACTIONS}
            activeAction={activeAction}
            isPending={actionMutation.isPending}
            onAction={handleAction}
          />
          {actionMutation.error && (
            <p className="text-sm text-[var(--color-destructive)]">
              {getErrorMessage(actionMutation.error)}
            </p>
          )}
          {actionResult && <ActionResultPanel result={actionResult} />}
        </CardContent>
      </Card>
    </div>
  );
}

function ConfidenceBanner({
  confidence,
  low,
}: {
  confidence: string;
  low: boolean;
}) {
  const colors: Record<string, string> = {
    high: "border-green-300 bg-green-50 text-green-900 dark:border-green-800 dark:bg-green-950 dark:text-green-100",
    medium:
      "border-yellow-300 bg-yellow-50 text-yellow-900 dark:border-yellow-800 dark:bg-yellow-950 dark:text-yellow-100",
    low: "border-red-300 bg-red-50 text-red-900 dark:border-red-800 dark:bg-red-950 dark:text-red-100",
  };
  return (
    <div className={`rounded-lg border px-4 py-3 text-sm ${colors[confidence] ?? colors.low}`}>
      Extraction confidence: <strong className="capitalize">{confidence}</strong>
      {low && " — some fields may be incomplete or unverified."}
    </div>
  );
}

function InsightCard({
  title,
  children,
  copyText,
  className = "",
}: {
  title: string;
  children: ReactNode;
  copyText?: string;
  className?: string;
}) {
  return (
    <Card hoverable className={className}>
      <CardHeader className="flex flex-row items-start justify-between space-y-0">
        <CardTitle className="text-base">{title}</CardTitle>
        {copyText && <CopyButton text={copyText} />}
      </CardHeader>
      <CardContent className="space-y-3">{children}</CardContent>
    </Card>
  );
}

function TypeSpecificCard({
  typeSpecific,
  documentType,
}: {
  typeSpecific: NonNullable<ExtractedKnowledge["type_specific"]>;
  documentType: ExtractedKnowledge["document_type"];
}) {
  const entries = Object.entries(typeSpecific).filter(([, value]) => {
    if (Array.isArray(value)) return value.length > 0;
    return Boolean(value);
  });
  if (!entries.length) return null;

  const copyText = entries
    .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : value}`)
    .join("\n");

  return (
    <InsightCard
      title={`${DOCUMENT_TYPE_LABELS[documentType]} Insights`}
      copyText={copyText}
      className="lg:col-span-2"
    >
      {entries.map(([key, value]) => (
        <div key={key}>
          <p className="text-xs uppercase text-[var(--color-muted-foreground)]">
            {key.replaceAll("_", " ")}
          </p>
          {Array.isArray(value) ? (
            <ul className="mt-1 list-inside list-disc text-sm">
              {value.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-1 text-sm">{value}</p>
          )}
        </div>
      ))}
    </InsightCard>
  );
}

function Field({ label, value }: { label: string; value?: string | null }) {
  if (!value) {
    return (
      <div>
        <p className="text-xs uppercase text-[var(--color-muted-foreground)]">{label}</p>
        <p className="mt-1 text-sm text-[var(--color-muted-foreground)]">—</p>
      </div>
    );
  }
  return (
    <div>
      <p className="text-xs uppercase text-[var(--color-muted-foreground)]">{label}</p>
      <p className="mt-1 text-sm">{value}</p>
    </div>
  );
}

function ListField({ label, items }: { label: string; items?: string[] | null }) {
  if (!items?.length) return <Field label={label} value={null} />;
  return (
    <div>
      <p className="text-xs uppercase text-[var(--color-muted-foreground)]">{label}</p>
      <ul className="mt-1 list-inside list-disc space-y-1 text-sm">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function NumbersList({
  numbers,
}: {
  numbers?: ExtractedKnowledge["important_numbers"];
}) {
  if (!numbers?.length) return null;
  return (
    <div>
      <p className="text-xs uppercase text-[var(--color-muted-foreground)]">Important Numbers</p>
      <div className="mt-2 space-y-2">
        {numbers.map((item) => (
          <div
            key={`${item.label}-${item.value}`}
            className="rounded-md border border-[var(--color-border)] p-2 text-sm"
          >
            <span className="font-medium">{item.label}:</span> {item.value}
            {item.context && (
              <p className="text-[var(--color-muted-foreground)]">{item.context}</p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function TagList({ items }: { items?: string[] | null }) {
  if (!items?.length) {
    return <p className="text-sm text-[var(--color-muted-foreground)]">—</p>;
  }
  return (
    <div className="flex flex-wrap gap-2">
      {items.map((item) => (
        <span
          key={item}
          className="rounded-full bg-[var(--color-muted)] px-3 py-1 text-sm"
        >
          {item}
        </span>
      ))}
    </div>
  );
}

function CopyButton({ text }: { text: string }) {
  if (!text.trim()) return null;
  return (
    <Button
      variant="ghost"
      size="sm"
      className="h-7 px-2 text-xs"
      onClick={() => void navigator.clipboard.writeText(text)}
    >
      Copy
    </Button>
  );
}

function ActionGroup({
  title,
  actions,
  activeAction,
  isPending,
  onAction,
}: {
  title: string;
  actions: { action: string; label: string }[];
  activeAction: string | null;
  isPending: boolean;
  onAction: (action: string) => void;
}) {
  return (
    <div>
      <p className="mb-2 text-sm font-medium">{title}</p>
      <div className="flex flex-wrap gap-2">
        {actions.map(({ action, label }) => (
          <Button
            key={action}
            variant="outline"
            size="sm"
            disabled={isPending}
            onClick={() => onAction(action)}
          >
            {isPending && activeAction === action ? "Generating..." : label}
          </Button>
        ))}
      </div>
    </div>
  );
}

function ActionResultPanel({ result }: { result: InsightActionResponse }) {
  const colors: Record<string, string> = {
    high: "text-green-700 dark:text-green-300",
    medium: "text-yellow-700 dark:text-yellow-300",
    low: "text-red-700 dark:text-red-300",
  };

  return (
    <div className="rounded-lg border border-[var(--color-border)] p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <p className="font-medium capitalize">{result.action.replaceAll("_", " ")}</p>
        <div className="flex items-center gap-2">
          <span className={`text-xs font-medium capitalize ${colors[result.confidence]}`}>
            {result.confidence} confidence
          </span>
          <CopyButton text={result.content} />
        </div>
      </div>
      {result.low_confidence && (
        <p className="mb-3 text-sm text-[var(--color-destructive)]">
          This answer could not be fully verified from the document.
        </p>
      )}
      <pre className="whitespace-pre-wrap text-sm">{result.content}</pre>
      {result.citations.length > 0 && (
        <div className="mt-4 space-y-2 border-t border-[var(--color-border)] pt-4">
          <p className="text-xs font-medium uppercase text-[var(--color-muted-foreground)]">
            Evidence
          </p>
          {result.citations.map((citation) => (
            <div
              key={citation.chunk_index}
              className="rounded-md bg-[var(--color-muted)] p-3 text-xs"
            >
              <p className="font-medium">
                Chunk {citation.chunk_index + 1} ·{" "}
                {(citation.similarity_score * 100).toFixed(1)}% match
              </p>
              <p className="mt-1 text-[var(--color-muted-foreground)]">{citation.excerpt}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function buildOverviewText(knowledge: ExtractedKnowledge): string {
  return [
    knowledge.main_topic && `Topic: ${knowledge.main_topic}`,
    `Type: ${DOCUMENT_TYPE_LABELS[knowledge.document_type]}`,
    knowledge.objectives?.length && `Objectives:\n- ${knowledge.objectives.join("\n- ")}`,
    knowledge.key_findings?.length && `Findings:\n- ${knowledge.key_findings.join("\n- ")}`,
  ]
    .filter(Boolean)
    .join("\n\n");
}
