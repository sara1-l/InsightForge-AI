import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { PageLoadingSkeleton } from "@/design-system";
import { useProject } from "@/features/projects/hooks";
import {
  useProjectChunksOverview,
  useProjectRetrievalStats,
  useRetrievalInspect,
  useSemanticSearch,
} from "@/features/search/hooks";
import { getErrorMessage } from "@/lib/api-client";

export function RetrievalDebugPage() {
  const { id = "" } = useParams();
  const { data: project, isLoading: projectLoading, error: projectError } = useProject(id);
  const {
    data: stats,
    isLoading: statsLoading,
    error: statsError,
    refetch: refetchStats,
  } = useProjectRetrievalStats(id);
  const {
    data: overview,
    isLoading: overviewLoading,
    error: overviewError,
    refetch: refetchOverview,
  } = useProjectChunksOverview(id);
  const search = useSemanticSearch();
  const inspect = useRetrievalInspect(id);
  const [query, setQuery] = useState("methodology");
  const [simulateLlm, setSimulateLlm] = useState(false);
  const [expandedChunkId, setExpandedChunkId] = useState<string | null>(null);

  async function handleInspect(event: FormEvent) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    await inspect.mutateAsync({ query: trimmed, top_k: 10, simulate_llm: simulateLlm });
  }

  if (projectLoading) return <PageLoadingSkeleton rows={4} />;
  if (projectError || !project) {
    return <p className="text-[var(--color-destructive)]">{getErrorMessage(projectError)}</p>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to={`/projects/${id}`}
            className="text-sm text-[var(--color-primary)] hover:underline"
          >
            ← Back to project
          </Link>
          <h1 className="mt-2 text-3xl font-bold">Retrieval Debug</h1>
          <p className="text-[var(--color-muted-foreground)]">
            Inspect chunks, embeddings, and semantic search for{" "}
            <span className="font-medium">{project.name}</span>
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => void refetchStats()}>
            Refresh stats
          </Button>
          <Button variant="outline" size="sm" asChild>
            <Link to={`/projects/${id}/search`}>Semantic Search</Link>
          </Button>
        </div>
      </div>

      {(statsLoading || overviewLoading) && <p>Loading retrieval data...</p>}
      {(statsError || overviewError) && (
        <p className="text-[var(--color-destructive)]">
          {getErrorMessage(statsError ?? overviewError)}
        </p>
      )}

      {stats && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <Card hoverable>
              <CardHeader className="pb-2">
                <CardTitle className="text-3xl">{stats.total_chunks}</CardTitle>
              </CardHeader>
            </Card>
            <Card hoverable>
              <CardHeader className="pb-2">
                <CardTitle className="text-3xl">{stats.total_embeddings}</CardTitle>
              </CardHeader>
            </Card>
            <Card hoverable>
              <CardHeader className="pb-2">
                <CardTitle className="text-3xl">
                  {stats.indexed_document_count}/{stats.document_count}
                </CardTitle>
              </CardHeader>
            </Card>
            <Card hoverable>
              <CardHeader className="pb-2">
                <CardTitle className="text-3xl">
                  {stats.avg_chunk_size?.toFixed(0) ?? "—"}
                </CardTitle>
              </CardHeader>
              <CardContent className="pt-0 text-xs text-[var(--color-muted-foreground)]">
                chars · {stats.avg_chunks_per_document?.toFixed(1) ?? "—"} chunks/doc
              </CardContent>
            </Card>
            <Card hoverable>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium leading-snug">
                  {stats.embedding_model}
                </CardTitle>
              </CardHeader>
              <CardContent className="pt-0 text-xs text-[var(--color-muted-foreground)]">
                dim={stats.embedding_dimension} · chunk={stats.chunk_size} · overlap=
                {stats.chunk_overlap}
              </CardContent>
            </Card>
          </div>

          <Card hoverable>
            <CardHeader>
              <CardTitle>Chunks per document</CardTitle>
            </CardHeader>
            <CardContent>
              {stats.documents.length === 0 ? (
                <p className="text-sm text-[var(--color-muted-foreground)]">
                  No documents uploaded yet.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b text-left">
                        <th className="pb-2 pr-4 font-medium">Document</th>
                        <th className="pb-2 pr-4 font-medium">Status</th>
                        <th className="pb-2 pr-4 font-medium">Chunks</th>
                        <th className="pb-2 pr-4 font-medium">Avg size</th>
                        <th className="pb-2 pr-4 font-medium">Method</th>
                        <th className="pb-2 font-medium">Time (s)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {stats.documents.map((doc) => (
                        <tr key={doc.document_id} className="border-b last:border-0">
                          <td className="py-3 pr-4">
                            <Link
                              to={`/projects/${id}/documents/${doc.document_id}`}
                              className="font-medium hover:underline"
                            >
                              {doc.document_title}
                            </Link>
                          </td>
                          <td className="py-3 pr-4 capitalize">{doc.status}</td>
                          <td className="py-3 pr-4">{doc.chunk_count}</td>
                          <td className="py-3 pr-4">{doc.avg_chunk_size?.toFixed(0) ?? "—"}</td>
                          <td className="py-3 pr-4">{doc.extraction_method ?? "—"}</td>
                          <td className="py-3">{doc.processing_time ?? "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </>
      )}

      <Card hoverable>
        <CardHeader>
          <CardTitle>Retrieval inspector</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <form onSubmit={handleInspect} className="flex flex-col gap-4 sm:flex-row sm:items-end">
            <div className="flex-1 space-y-2">
              <Label htmlFor="debug-query">Test query</Label>
              <Input
                id="debug-query"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="methodology, results, dataset..."
              />
            </div>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={simulateLlm}
                onChange={(e) => setSimulateLlm(e.target.checked)}
              />
              Simulate LLM
            </label>
            <Button type="submit" disabled={inspect.isPending}>
              {inspect.isPending ? "Inspecting..." : "Run inspector"}
            </Button>
          </form>

          {inspect.data && (
            <div className="space-y-4 rounded-lg border border-[var(--color-border)] p-4">
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <Metric label="Embedding" value={`${inspect.data.embedding_ms}ms`} />
                <Metric label="Retrieval" value={`${inspect.data.retrieval_ms}ms`} />
                <Metric label="Total" value={`${inspect.data.total_ms}ms`} />
                <Metric
                  label="Chunks"
                  value={`${inspect.data.chunks_returned} / ${inspect.data.chunks_searched}`}
                />
              </div>
              <p className="text-sm text-[var(--color-muted-foreground)]">
                Documents searched: {inspect.data.documents_searched} · Embedding preview: [
                {inspect.data.embedding_preview.join(", ")}]
              </p>

              {inspect.data.llm_provider && (
                <div className="rounded-md bg-[var(--color-muted)] p-3 text-sm">
                  <p className="font-medium">LLM: {inspect.data.llm_provider} / {inspect.data.llm_model}</p>
                  <p className="text-[var(--color-muted-foreground)]">
                    Context: {inspect.data.llm_context_char_count} chars · ~
                    {inspect.data.llm_context_token_estimate} tokens · {inspect.data.llm_ms}ms
                  </p>
                  {inspect.data.llm_response_preview && (
                    <pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap text-xs">
                      {inspect.data.llm_response_preview}
                    </pre>
                  )}
                </div>
              )}

              {inspect.data.results.map((result) => (
                <div key={result.chunk_id} className="rounded-md border p-3 text-sm">
                  <div className="flex flex-wrap justify-between gap-2">
                    <span className="font-medium">
                      #{result.rank} {result.document_title} · chunk {result.chunk_index + 1}
                    </span>
                    <span className="rounded-full bg-[var(--color-muted)] px-2 py-0.5 text-xs">
                      {result.similarity_percent}% match
                    </span>
                  </div>
                  {result.match_highlights.length > 0 && (
                    <p className="mt-1 text-xs text-[var(--color-muted-foreground)]">
                      Matched: {result.match_highlights.join(", ")}
                    </p>
                  )}
                  <p className="mt-2 line-clamp-3">{result.chunk_preview}</p>
                  <p className="mt-1 text-xs text-[var(--color-muted-foreground)]">
                    {result.char_count} chars · ~{result.token_estimate} tokens
                  </p>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card hoverable>
        <CardHeader>
          <CardTitle>Quick semantic search</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <Button
            variant="outline"
            disabled={search.isPending}
            onClick={() => void search.mutateAsync({ query, project_id: id, top_k: 10 })}
          >
            {search.isPending ? "Searching..." : "Quick search"}
          </Button>

          {search.data && (
            <div className="space-y-3 rounded-lg border border-[var(--color-border)] p-4">
              <p className="text-sm">
                Query: <span className="font-medium">&quot;{search.data.query}&quot;</span>
              </p>
              <p className="text-sm text-[var(--color-muted-foreground)]">
                Searched {search.data.searched_document_count} indexed document
                {search.data.searched_document_count === 1 ? "" : "s"} · matched{" "}
                {search.data.matched_document_count} document
                {search.data.matched_document_count === 1 ? "" : "s"} ·{" "}
                {search.data.results.length} chunk result
                {search.data.results.length === 1 ? "" : "s"}
              </p>
              {search.data.searched_document_count > 1 &&
                search.data.matched_document_count > 1 && (
                  <p className="rounded-md bg-green-50 px-3 py-2 text-sm text-green-800 dark:bg-green-950 dark:text-green-200">
                    Cross-document search verified: results span multiple documents in this project.
                  </p>
                )}

              {search.data.results.length === 0 ? (
                <p className="text-sm text-[var(--color-muted-foreground)]">No results.</p>
              ) : (
                search.data.results.map((result, rank) => (
                  <div
                    key={result.chunk_id}
                    className="rounded-md border border-[var(--color-border)] p-3"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-sm font-medium">
                        #{rank + 1} · {result.document_title}
                      </p>
                      <span className="rounded-full bg-[var(--color-muted)] px-2 py-1 text-xs">
                        similarity {(result.similarity_score * 100).toFixed(2)}%
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-[var(--color-muted-foreground)]">
                      chunk #{result.chunk_index + 1} · doc {result.document_id.slice(0, 8)}...
                    </p>
                    <p className="mt-2 line-clamp-3 text-sm">{result.chunk_text}</p>
                  </div>
                ))
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {overview && (
        <Card hoverable>
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <div>
                <CardTitle>Chunk &amp; embedding inspector</CardTitle>
              </div>
              <Button variant="outline" size="sm" onClick={() => void refetchOverview()}>
                Refresh chunks
              </Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            {overview.chunks.length === 0 ? (
              <p className="text-sm text-[var(--color-muted-foreground)]">
                No chunks indexed yet. Upload documents and wait for processing to complete.
              </p>
            ) : (
              overview.chunks.map((chunk) => {
                const isExpanded = expandedChunkId === chunk.chunk_id;
                return (
                  <div
                    key={chunk.chunk_id}
                    className="rounded-md border border-[var(--color-border)] p-3"
                  >
                    <button
                      type="button"
                      className="flex w-full items-start justify-between gap-3 text-left"
                      onClick={() =>
                        setExpandedChunkId(isExpanded ? null : chunk.chunk_id)
                      }
                    >
                      <div>
                        <p className="text-sm font-medium">
                          {chunk.document_title} · chunk #{chunk.chunk_index + 1}
                        </p>
                        <p className="mt-1 line-clamp-2 text-sm text-[var(--color-muted-foreground)]">
                          {chunk.chunk_text}
                        </p>
                      </div>
                      <span className="shrink-0 text-xs text-[var(--color-muted-foreground)]">
                        {isExpanded ? "Hide" : "Inspect"}
                      </span>
                    </button>

                    {isExpanded && (
                      <div className="mt-3 space-y-2 border-t border-[var(--color-border)] pt-3 text-xs">
                        <p>
                          <span className="font-medium">Characters:</span> {chunk.char_count}
                        </p>
                        <p>
                          <span className="font-medium">Token estimate:</span>{" "}
                          {chunk.token_estimate ?? Math.ceil(chunk.char_count / 4)}
                        </p>
                        <p>
                          <span className="font-medium">Embedding:</span>{" "}
                          {chunk.has_embedding !== false ? "generated" : "missing"}
                        </p>
                        <p>
                          <span className="font-medium">Embedding L2 norm:</span>{" "}
                          {chunk.embedding_norm.toFixed(6)} (normalized ≈ 1.0)
                        </p>
                        <p>
                          <span className="font-medium">Preview (first 8 dims):</span>{" "}
                          [{chunk.embedding_preview.join(", ")}]
                        </p>
                        <p>
                          <span className="font-medium">Metadata:</span>{" "}
                          {JSON.stringify(chunk.chunk_metadata)}
                        </p>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-[var(--color-border)] p-3">
      <p className="text-xs text-[var(--color-muted-foreground)]">{label}</p>
      <p className="text-lg font-semibold">{value}</p>
    </div>
  );
}
