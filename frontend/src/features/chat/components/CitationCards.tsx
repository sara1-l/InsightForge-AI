import { ChevronDown, ExternalLink, FileText } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { cn } from "@/lib/utils";
import type { ChatCitation } from "@/types/chat";
import type { RetrievalChunkTrace } from "@/types/explainability";
import { SourceInspector } from "@/features/explainability/components/SourceInspector";

interface CitationCardsProps {
  citations: ChatCitation[];
  projectId: string;
  retrievalChunks?: RetrievalChunkTrace[];
  documentTitles?: Record<string, string>;
}

export function CitationCards({
  citations,
  projectId,
  retrievalChunks = [],
  documentTitles,
}: CitationCardsProps) {
  const [expanded, setExpanded] = useState(false);
  const [selectedChunkId, setSelectedChunkId] = useState<string | null>(null);

  if (!citations.length) return null;

  const selectedChunk =
    retrievalChunks.find((chunk) => chunk.chunk_id === selectedChunkId) ?? null;

  return (
    <>
      <div className="mt-4 space-y-2">
        <button
          type="button"
          onClick={() => setExpanded((value) => !value)}
          className="flex w-full items-center justify-between rounded-[var(--radius-md)] bg-muted/50 px-3 py-2 text-left text-xs font-medium text-muted-foreground transition-colors hover:bg-muted"
        >
          <span className="flex items-center gap-2">
            <FileText className="h-3.5 w-3.5" />
            {citations.length} source{citations.length === 1 ? "" : "s"}
          </span>
          <ChevronDown className={cn("h-4 w-4 transition-transform duration-200", expanded && "rotate-180")} />
        </button>

        {expanded && (
          <div className="grid gap-2 sm:grid-cols-2">
            {citations.map((citation) => (
              <CitationCard
                key={`${citation.chunk_id}-${citation.chunk_index}`}
                citation={citation}
                projectId={projectId}
                onInspect={
                  retrievalChunks.length
                    ? () => setSelectedChunkId(citation.chunk_id)
                    : undefined
                }
              />
            ))}
          </div>
        )}

        {!expanded && (
          <div className="flex flex-wrap gap-2">
            {citations.slice(0, 3).map((citation, index) => (
              <button
                type="button"
                key={`${citation.chunk_id}-chip`}
                onClick={() =>
                  retrievalChunks.length ? setSelectedChunkId(citation.chunk_id) : setExpanded(true)
                }
                className="inline-flex items-center gap-1.5 rounded-full border border-border/70 bg-white/60 px-2.5 py-1 text-[0.65rem] font-medium text-foreground"
              >
                <span className="flex h-4 w-4 items-center justify-center rounded-full bg-primary text-[0.6rem] text-primary-foreground">
                  {index + 1}
                </span>
                <span className="max-w-[10rem] truncate">{citation.document_title}</span>
              </button>
            ))}
            {citations.length > 3 && (
              <button
                type="button"
                onClick={() => setExpanded(true)}
                className="rounded-full border border-dashed border-border px-2.5 py-1 text-[0.65rem] text-muted-foreground"
              >
                +{citations.length - 3} more
              </button>
            )}
          </div>
        )}
      </div>
      <SourceInspector
        open={selectedChunk != null}
        onClose={() => setSelectedChunkId(null)}
        chunk={selectedChunk}
        projectId={projectId}
        documentTitle={
          selectedChunk?.document_id ? documentTitles?.[selectedChunk.document_id] : undefined
        }
      />
    </>
  );
}

function CitationCard({
  citation,
  projectId,
  onInspect,
}: {
  citation: ChatCitation;
  projectId: string;
  onInspect?: () => void;
}) {
  const match = (citation.similarity_percent ?? citation.similarity_score * 100).toFixed(0);

  return (
    <div className="rounded-[var(--radius-lg)] border border-border/60 bg-white/70 p-3 shadow-[var(--shadow-xs)] transition-all duration-200 hover:-translate-y-0.5 hover:shadow-[var(--shadow-sm)]">
      <div className="flex items-start justify-between gap-2">
        <p className="line-clamp-2 text-sm font-medium text-foreground">{citation.document_title}</p>
        <span className="shrink-0 rounded-full bg-accent/20 px-2 py-0.5 text-[0.65rem] font-semibold text-secondary">
          {match}%
        </span>
      </div>
      {citation.excerpt && (
        <p className="mt-2 line-clamp-3 text-xs leading-relaxed text-muted-foreground">{citation.excerpt}</p>
      )}
      <div className="mt-3 flex flex-wrap gap-3">
        {onInspect && (
          <button
            type="button"
            onClick={onInspect}
            className="text-xs font-medium text-secondary hover:text-foreground"
          >
            Inspect source
          </button>
        )}
        <Link
          to={`/projects/${projectId}/documents/${citation.document_id}`}
          className="inline-flex items-center gap-1 text-xs font-medium text-secondary hover:text-foreground"
        >
          Open source
          <ExternalLink className="h-3 w-3" />
        </Link>
      </div>
    </div>
  );
}
