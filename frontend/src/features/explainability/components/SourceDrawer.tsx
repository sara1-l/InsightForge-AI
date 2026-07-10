import { AnimatePresence, motion } from "framer-motion";
import { ExternalLink, X } from "lucide-react";
import { Link } from "react-router-dom";
import { Button, Badge } from "@/design-system";
import { cn } from "@/lib/utils";
import type { RetrievalChunkTrace } from "@/types/explainability";

interface SourceDrawerProps {
  open: boolean;
  onClose: () => void;
  chunks: RetrievalChunkTrace[];
  projectId: string;
  documentTitles?: Record<string, string>;
  onInspectChunk?: (chunk: RetrievalChunkTrace) => void;
}

export function SourceDrawer({
  open,
  onClose,
  chunks,
  projectId,
  documentTitles,
  onInspectChunk,
}: SourceDrawerProps) {
  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50">
          <motion.button
            type="button"
            className="absolute inset-0 bg-primary/30 backdrop-blur-sm"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            aria-label="Close source drawer overlay"
          />
          <motion.aside
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 300, damping: 30 }}
            className="absolute right-0 top-0 flex h-full w-full max-w-2xl flex-col border-l border-border/60 bg-background shadow-[var(--shadow-xl)]"
          >
            <div className="flex items-start justify-between gap-4 border-b border-border/50 p-5">
              <div>
                <h2 className="text-lg font-semibold text-foreground">View Sources</h2>
                <p className="mt-1 text-sm text-muted-foreground">
                  Every retrieved chunk that informed this answer.
                </p>
              </div>
              <Button variant="ghost" size="icon" onClick={onClose} aria-label="Close drawer">
                <X className="h-4 w-4" />
              </Button>
            </div>

            <div className="flex-1 space-y-3 overflow-y-auto p-5">
              {chunks.map((chunk) => {
                const title =
                  (chunk.document_id && documentTitles?.[chunk.document_id]) || "Source document";
                return (
                  <div
                    key={chunk.id}
                    className="rounded-[var(--radius-lg)] border border-border/60 bg-white/65 p-4 shadow-[var(--shadow-xs)]"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <p className="text-sm font-semibold text-foreground">{title}</p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          Chunk {chunk.chunk_index + 1}
                          {chunk.page_number != null ? ` · Page ${chunk.page_number}` : ""}
                          {` · Rank ${chunk.retrieved_rank}`}
                        </p>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        {chunk.similarity_percent != null && (
                          <Badge variant="accent">
                            {Math.round(chunk.similarity_percent)}% similarity
                          </Badge>
                        )}
                        {chunk.used_in_final_citation && <Badge variant="success">Cited</Badge>}
                      </div>
                    </div>

                    <p className="mt-3 text-sm leading-relaxed text-foreground">
                      {chunk.highlighted_passage || "No preview available."}
                    </p>

                    <div className="mt-4 flex flex-wrap gap-2">
                      {onInspectChunk && (
                        <Button variant="outline" size="sm" onClick={() => onInspectChunk(chunk)}>
                          Inspect source
                        </Button>
                      )}
                      {chunk.document_id && (
                        <Button variant="ghost" size="sm" asChild>
                          <Link to={`/projects/${projectId}/documents/${chunk.document_id}`}>
                            Open document
                            <ExternalLink className="ml-1 h-3.5 w-3.5" />
                          </Link>
                        </Button>
                      )}
                    </div>
                  </div>
                );
              })}
              {!chunks.length && (
                <p className={cn("text-sm text-muted-foreground")}>No retrieved chunks available.</p>
              )}
            </div>
          </motion.aside>
        </div>
      )}
    </AnimatePresence>
  );
}
