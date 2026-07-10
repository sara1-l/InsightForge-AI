import { ExternalLink, FileText } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Modal } from "@/design-system";
import type { RetrievalChunkTrace } from "@/types/explainability";

interface SourceInspectorProps {
  open: boolean;
  onClose: () => void;
  chunk: RetrievalChunkTrace | null;
  projectId: string;
  documentTitle?: string;
}

export function SourceInspector({
  open,
  onClose,
  chunk,
  projectId,
  documentTitle,
}: SourceInspectorProps) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      size="lg"
      title={documentTitle ?? "Source evidence"}
      description="Inspect the exact retrieved passage and provenance details."
    >
      {!chunk ? (
        <p className="text-sm text-muted-foreground">No source selected.</p>
      ) : (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="outline">Chunk {chunk.chunk_index + 1}</Badge>
            {chunk.page_number != null && <Badge variant="outline">Page {chunk.page_number}</Badge>}
            {chunk.similarity_percent != null && (
              <Badge variant="accent">{Math.round(chunk.similarity_percent)}% similarity</Badge>
            )}
            <Badge variant="outline">Rank {chunk.retrieved_rank}</Badge>
          </div>

          <div className="rounded-[var(--radius-lg)] border border-border/60 bg-muted/30 p-4">
            <p className="text-sm leading-relaxed text-foreground">
              {chunk.highlighted_passage || "No highlighted passage available."}
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <InspectorStat label="Chunk length" value={chunk.chunk_length != null ? `${chunk.chunk_length} chars` : "—"} />
            <InspectorStat label="Used in final citation" value={chunk.used_in_final_citation ? "Yes" : "No"} />
            <InspectorStat label="Used in prompt" value={chunk.used_in_prompt ? "Yes" : "No"} />
            <InspectorStat label="Chunk ID" value={chunk.chunk_id ?? "—"} mono />
          </div>

          <div className="rounded-[var(--radius-lg)] border border-border/60 bg-white/60 p-4">
            <div className="mb-2 flex items-center gap-2">
              <FileText className="h-4 w-4 text-secondary" />
              <h3 className="text-sm font-semibold text-foreground">Metadata</h3>
            </div>
            <pre className="max-h-56 overflow-auto whitespace-pre-wrap text-xs text-muted-foreground">
              {JSON.stringify(chunk.metadata, null, 2)}
            </pre>
          </div>

          {chunk.document_id && (
            <Link
              to={`/projects/${projectId}/documents/${chunk.document_id}`}
              className="inline-flex items-center gap-1 text-sm font-medium text-secondary hover:text-foreground"
            >
              Open document
              <ExternalLink className="h-3.5 w-3.5" />
            </Link>
          )}
        </div>
      )}
    </Modal>
  );
}

function InspectorStat({
  label,
  value,
  mono = false,
}: {
  label: string;
  value: string;
  mono?: boolean;
}) {
  return (
    <div className="rounded-[var(--radius-md)] border border-border/50 bg-white/60 p-3">
      <p className="text-xs uppercase tracking-[0.12em] text-muted-foreground">{label}</p>
      <p className={mono ? "mt-1 break-all font-mono text-xs text-foreground" : "mt-1 text-sm font-medium text-foreground"}>
        {value}
      </p>
    </div>
  );
}
