import { useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { toast } from "@/components/feedback";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { EmptyState, PageHeader } from "@/design-system";
import { useDocuments } from "@/features/documents/hooks";
import { useProject } from "@/features/projects/hooks";
import { useAgentRun, useAgentRuns, useClearAgentMemory, useStartAgentRun } from "@/features/agent/hooks";
import { useCreateBookmark, useCreateNote } from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";
import { formatDate } from "@/lib/utils";
import type {
  AgentSessionDetail,
  AgentStepDetail,
  ResearchMode,
} from "@/types/agent";
import { RESEARCH_MODE_LABELS } from "@/types/agent";

function stepStatusColor(status: AgentStepDetail["status"]) {
  if (status === "completed") return "bg-green-100 text-green-800";
  if (status === "running") return "bg-blue-100 text-blue-800";
  if (status === "failed") return "bg-red-100 text-red-800";
  if (status === "skipped") return "bg-slate-100 text-slate-700";
  return "bg-yellow-100 text-yellow-800";
}

function formatFinalList(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
}

function sessionSummary(session: AgentSessionDetail | undefined) {
  if (!session?.final_output) return null;
  const output = session.final_output;
  return {
    summary: typeof output.summary === "string" ? output.summary : "",
    keyFindings: formatFinalList(output.key_findings),
    retrievedFacts: formatFinalList(output.retrieved_facts),
    aiInterpretation: formatFinalList(output.ai_interpretation),
    suggestions: formatFinalList(output.suggestions),
  };
}

export function ResearchAgentPage() {
  const { id: projectId = "" } = useParams();
  const { data: project } = useProject(projectId);
  const { data: documents } = useDocuments(projectId);
  const runsQuery = useAgentRuns(projectId);

  const [goal, setGoal] = useState("");
  const [researchMode, setResearchMode] = useState<ResearchMode>("deep_research");
  const [customInstructions, setCustomInstructions] = useState("");
  const [useAllDocs, setUseAllDocs] = useState(true);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);

  const runQuery = useAgentRun(activeSessionId);
  const startRun = useStartAgentRun(projectId);
  const clearMemory = useClearAgentMemory(projectId, activeSessionId ?? "");
  const createNote = useCreateNote();
  const createBookmark = useCreateBookmark();

  const completedDocs = documents?.items.filter((doc) => doc.status === "completed") ?? [];
  const activeSession = runQuery.data;
  const summary = sessionSummary(activeSession);

  const toolsUsed = useMemo(() => activeSession?.tools_used ?? [], [activeSession]);
  const documentsUsed = useMemo(() => activeSession?.documents_used ?? [], [activeSession]);

  function toggleDoc(id: string) {
    setUseAllDocs(false);
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  async function handleRun() {
    try {
      const result = await startRun.mutateAsync({
        goal,
        research_mode: researchMode,
        document_ids: useAllDocs ? undefined : selectedDocIds,
        custom_instructions: customInstructions || undefined,
      });
      setActiveSessionId(result.id);
    } catch (error) {
      toast.error("Agent run failed", getErrorMessage(error));
    }
  }

  async function handleSaveNote() {
    if (!activeSession?.final_output) return;
    try {
      await createNote.mutateAsync({
        project_id: projectId,
        source_type: "ai_response",
        title: `Agent summary: ${activeSession.goal.slice(0, 80)}`,
        content:
          typeof activeSession.final_output.summary === "string"
            ? activeSession.final_output.summary
            : "Research agent output",
        format: "markdown",
      });
      toast.success("Saved to notes");
    } catch (error) {
      toast.error("Could not save note", getErrorMessage(error));
    }
  }

  async function handleBookmarkRun() {
    if (!activeSession) return;
    try {
      await createBookmark.mutateAsync({
        project_id: projectId,
        target_type: "search_result",
        target_id: activeSession.id,
        title: `Agent run: ${activeSession.goal.slice(0, 80)}`,
        summary:
          typeof activeSession.final_output?.summary === "string"
            ? activeSession.final_output.summary
            : activeSession.goal,
        snapshot: {
          session_id: activeSession.id,
          research_mode: activeSession.research_mode,
          tools_used: activeSession.tools_used,
        },
      });
      toast.success("Bookmarked");
    } catch (error) {
      toast.error("Could not bookmark", getErrorMessage(error));
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        backHref={`/projects/${projectId}`}
        backLabel="← Back to project"
        title="AI Research Agent"
        description={`${project?.name ?? "Project"} — autonomous planning, tool execution, and evidence-based research output.`}
      />

      <div className="grid gap-4 xl:grid-cols-[360px_1fr]">
        <div className="space-y-4">
          <Card hoverable>
            <CardHeader>
              <CardTitle>Goal</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="goal">Research goal</Label>
                <Input
                  id="goal"
                  value={goal}
                  onChange={(event) => setGoal(event.target.value)}
                  placeholder="Research Explainable AI in Healthcare"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="mode">Research mode</Label>
                <select
                  id="mode"
                  className="w-full rounded-md border px-3 py-2 text-sm"
                  value={researchMode}
                  onChange={(event) => setResearchMode(event.target.value as ResearchMode)}
                >
                  {Object.entries(RESEARCH_MODE_LABELS).map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="instructions">Custom instructions</Label>
                <textarea
                  id="instructions"
                  className="min-h-[88px] w-full rounded-md border px-3 py-2 text-sm"
                  value={customInstructions}
                  onChange={(event) => setCustomInstructions(event.target.value)}
                  placeholder="Focus on methodology, highlight contradictions, and recommend future work."
                />
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <Label>Document scope</Label>
                  <label className="flex items-center gap-2 text-xs">
                    <input
                      type="checkbox"
                      checked={useAllDocs}
                      onChange={(event) => setUseAllDocs(event.target.checked)}
                    />
                    Entire project
                  </label>
                </div>
                <div className="max-h-40 space-y-1 overflow-y-auto rounded-md border p-2 text-sm">
                  {completedDocs.map((doc) => (
                    <label key={doc.id} className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        disabled={useAllDocs}
                        checked={useAllDocs || selectedDocIds.includes(doc.id)}
                        onChange={() => toggleDoc(doc.id)}
                      />
                      <span className="truncate">{doc.title}</span>
                    </label>
                  ))}
                  {completedDocs.length === 0 && (
                    <p className="text-[var(--color-muted-foreground)]">No completed documents yet.</p>
                  )}
                </div>
              </div>

              <Button
                className="w-full"
                onClick={() => void handleRun()}
                disabled={
                  startRun.isPending || goal.trim().length < 3 || (!useAllDocs && selectedDocIds.length === 0)
                }
              >
                {startRun.isPending ? "Running Agent..." : "Run Agent"}
              </Button>
            </CardContent>
          </Card>

          <Card hoverable>
            <CardHeader>
              <CardTitle>History</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {runsQuery.data?.items.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setActiveSessionId(item.id)}
                  className={`w-full rounded-md border px-3 py-2 text-left text-sm transition hover:bg-[var(--color-muted)] ${
                    activeSessionId === item.id ? "border-[var(--color-primary)]" : ""
                  }`}
                >
                  <div className="font-medium">{item.goal}</div>
                  <div className="text-xs text-[var(--color-muted-foreground)]">
                    {RESEARCH_MODE_LABELS[item.research_mode]} · {item.status} · {formatDate(item.updated_at)}
                  </div>
                </button>
              ))}
              {!runsQuery.data?.items.length && (
                <EmptyState
                  title="No agent runs yet"
                  description="Start a run to generate a plan, execute tools, and capture a research summary here."
                  className="min-h-[180px]"
                />
              )}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-4">
          {!activeSessionId && (
            <Card hoverable>
              <CardContent className="py-12 text-center text-[var(--color-muted-foreground)]">
                Start an agent run or select one from history to inspect the plan, tool activity, and outputs.
              </CardContent>
            </Card>
          )}

          {activeSessionId && runQuery.isLoading && <p>Loading agent run...</p>}

          {activeSession && (
            <>
              <Card hoverable>
                <CardHeader>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <CardTitle>Execution Overview</CardTitle>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => void clearMemory.mutateAsync()}
                        disabled={!activeSessionId || clearMemory.isPending}
                      >
                        {clearMemory.isPending ? "Clearing..." : "Clear Memory"}
                      </Button>
                      <Button variant="outline" size="sm" onClick={() => void handleSaveNote()}>
                        Save Note
                      </Button>
                      <Button variant="outline" size="sm" onClick={() => void handleBookmarkRun()}>
                        Bookmark Run
                      </Button>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div>
                    <p className="text-sm font-medium">Goal</p>
                    <p className="text-sm text-[var(--color-muted-foreground)]">{activeSession.goal}</p>
                  </div>
                  {activeSession.error_message && (
                    <p className="text-sm text-[var(--color-destructive)]">{activeSession.error_message}</p>
                  )}
                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="rounded-md border p-3">
                      <p className="text-sm font-medium">Tools Used</p>
                      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                        {toolsUsed.map((tool) => (
                          <li key={tool}>{tool}</li>
                        ))}
                        {!toolsUsed.length && <li>No tools recorded yet.</li>}
                      </ul>
                    </div>
                    <div className="rounded-md border p-3">
                      <p className="text-sm font-medium">Documents Used</p>
                      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                        {documentsUsed.map((title) => (
                          <li key={title}>{title}</li>
                        ))}
                        {!documentsUsed.length && <li>No documents recorded yet.</li>}
                      </ul>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card hoverable>
                <CardHeader>
                  <CardTitle>Execution Plan</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {activeSession.plan.map((step) => (
                    <div key={step.step_id} className="rounded-md border p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <p className="font-medium">
                            {step.step_number}. {step.title}
                          </p>
                          <p className="text-xs text-[var(--color-muted-foreground)]">
                            Tool: {step.tool_name}
                          </p>
                        </div>
                        <span className={`rounded-full px-2 py-1 text-xs font-medium ${stepStatusColor(step.status)}`}>
                          {step.status}
                        </span>
                      </div>
                      {step.description && (
                        <p className="mt-2 text-sm text-[var(--color-muted-foreground)]">{step.description}</p>
                      )}
                      {step.progress_message && (
                        <p className="mt-2 text-sm">{step.progress_message}</p>
                      )}
                      {step.documents_used.length > 0 && (
                        <p className="mt-2 text-xs text-[var(--color-muted-foreground)]">
                          Documents: {step.documents_used.join(", ")}
                        </p>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>

              <Card hoverable>
                <CardHeader>
                  <CardTitle>Tool Activity Timeline</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {activeSession.steps.map((step) => (
                    <div key={step.step_id} className="rounded-md border p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="font-medium">
                          Step {step.step_number}: {step.title}
                        </div>
                        <span className={`rounded-full px-2 py-1 text-xs font-medium ${stepStatusColor(step.status)}`}>
                          {step.status}
                        </span>
                      </div>
                      {step.output_data && (
                        <pre className="mt-3 overflow-x-auto rounded-md bg-[var(--color-muted)] p-3 text-xs">
                          {JSON.stringify(step.output_data, null, 2)}
                        </pre>
                      )}
                      {step.artifact_type && (
                        <p className="mt-2 text-xs text-[var(--color-muted-foreground)]">
                          Artifact: {step.artifact_type}
                          {step.artifact_id ? ` (${step.artifact_id})` : ""}
                        </p>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>

              {summary && (
                <Card hoverable>
                  <CardHeader>
                    <CardTitle>Final Output</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div>
                      <h3 className="font-semibold">Summary</h3>
                      <p className="mt-1 text-sm">{summary.summary}</p>
                    </div>

                    <OutputList title="Key Findings" items={summary.keyFindings} />
                    <OutputList title="Retrieved Facts" items={summary.retrievedFacts} />
                    <OutputList title="AI Interpretation" items={summary.aiInterpretation} />
                    <OutputList title="Suggestions" items={summary.suggestions} />
                  </CardContent>
                </Card>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function OutputList({ title, items }: { title: string; items: string[] }) {
  return (
    <div>
      <h3 className="font-semibold">{title}</h3>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
        {items.length ? items.map((item) => <li key={item}>{item}</li>) : <li>No items.</li>}
      </ul>
    </div>
  );
}
