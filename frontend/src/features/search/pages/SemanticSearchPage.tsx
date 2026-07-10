import { Search, Sparkles } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardIcon,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { EmptyState, PageHeader, PageLoadingSkeleton } from "@/design-system";
import { Label } from "@/components/ui/label";
import { useProject } from "@/features/projects/hooks";
import { useSemanticSearch } from "@/features/search/hooks";
import { getErrorMessage } from "@/lib/api-client";
import type { SemanticSearchResult } from "@/types/search";

function highlightText(text: string, highlights: string[] = []) {
  if (!highlights.length) return text;
  const pattern = new RegExp(`(${highlights.map((h) => h.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  const parts = text.split(pattern);
  return parts.map((part, i) =>
    highlights.some((h) => h.toLowerCase() === part.toLowerCase()) ? (
      <mark key={i} className="rounded bg-yellow-200 px-0.5 dark:bg-yellow-900">
        {part}
      </mark>
    ) : (
      part
    )
  );
}

function ResultCard({
  result,
  projectId,
  rank,
}: {
  result: SemanticSearchResult;
  projectId: string;
  rank?: number;
}) {
  const matchPct = result.similarity_percent ?? result.similarity_score * 100;
  return (
    <Card hoverable>
      <CardHeader className="pb-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="text-base">
            {rank != null && <span className="text-[var(--color-muted-foreground)]">#{rank} · </span>}
            {result.document_title}
          </CardTitle>
          <span
            className={`rounded-full px-3 py-1 text-xs font-medium ${
              matchPct >= 55
                ? "bg-green-100 text-green-800 dark:bg-green-950 dark:text-green-200"
                : matchPct >= 28
                  ? "bg-yellow-100 text-yellow-800 dark:bg-yellow-950 dark:text-yellow-200"
                  : "bg-orange-100 text-orange-800 dark:bg-orange-950 dark:text-orange-200"
            }`}
          >
            {matchPct.toFixed(1)}% Match
          </span>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <p className="whitespace-pre-wrap text-sm leading-relaxed">
          {highlightText(result.chunk_text, result.match_highlights)}
        </p>
        <Button variant="outline" size="sm" asChild>
          <Link to={`/projects/${projectId}/documents/${result.document_id}`}>
            Open source document
          </Link>
        </Button>
      </CardContent>
    </Card>
  );
}

export function SemanticSearchPage() {
  const { id = "" } = useParams();
  const { data: project, isLoading: projectLoading, error: projectError } = useProject(id);
  const search = useSemanticSearch();
  const [query, setQuery] = useState("");
  const [viewMode, setViewMode] = useState<"flat" | "grouped">("grouped");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    try {
      await search.mutateAsync({ query: trimmed, project_id: id, top_k: 10 });
    } catch {
      // shown below
    }
  }

  if (projectLoading) return <PageLoadingSkeleton rows={3} />;
  if (projectError || !project) {
    return <p className="text-[var(--color-destructive)]">{getErrorMessage(projectError)}</p>;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        backHref={`/projects/${id}`}
        backLabel="← Back to project"
        title="Semantic Search"
        description={`Vector search across all indexed documents in ${project.name}.`}
      />

      <Card hoverable>
        <CardHeader>
          <div className="flex items-center gap-3">
            <CardIcon icon={Search} />
            <CardTitle>Query your knowledge base</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex flex-col gap-4 sm:flex-row">
            <div className="flex-1 space-y-2">
              <Label htmlFor="query">Search query</Label>
              <Input
                id="query"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="What methodology was used?"
                required
              />
            </div>
            <div className="flex items-end">
              <Button type="submit" disabled={search.isPending}>
                {search.isPending ? "Searching..." : "Search"}
              </Button>
            </div>
          </form>
          {search.error && (
            <p className="mt-4 text-sm text-[var(--color-destructive)]">
              {getErrorMessage(search.error)}
            </p>
          )}
        </CardContent>
      </Card>

      {search.data && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-lg)] border border-border/50 bg-white/55 px-4 py-3">
            <p className="text-sm text-[var(--color-muted-foreground)]">
              {search.data.results.length} result(s) · {search.data.searched_document_count} documents
              searched · {search.data.matched_document_count} matched
              {search.data.retrieval_ms != null && ` · ${search.data.retrieval_ms.toFixed(0)}ms`}
            </p>
            <div className="flex gap-2">
              <Button
                variant={viewMode === "grouped" ? "default" : "outline"}
                size="sm"
                onClick={() => setViewMode("grouped")}
              >
                By document
              </Button>
              <Button
                variant={viewMode === "flat" ? "default" : "outline"}
                size="sm"
                onClick={() => setViewMode("flat")}
              >
                By rank
              </Button>
            </div>
          </div>

          {search.data.results.length === 0 ? (
            <EmptyState
              icon={Sparkles}
              title="No matching chunks found"
              description="Try a broader question, different terminology, or fewer assumptions in the query."
            />
          ) : viewMode === "grouped" && search.data.grouped_results?.length ? (
            search.data.grouped_results.map((group) => (
              <Card key={group.document_id} hoverable>
                <CardHeader>
                  <CardTitle className="text-base">{group.document_title}</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {group.chunks.map((chunk) => (
                    <ResultCard
                      key={chunk.chunk_id}
                      result={chunk}
                      projectId={id}
                      rank={chunk.rank}
                    />
                  ))}
                </CardContent>
              </Card>
            ))
          ) : (
            search.data.results.map((result) => (
              <ResultCard key={result.chunk_id} result={result} projectId={id} rank={result.rank} />
            ))
          )}
        </div>
      )}
    </div>
  );
}
