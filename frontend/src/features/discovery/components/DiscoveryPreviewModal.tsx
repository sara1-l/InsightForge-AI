import { ExternalLink, FileText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { BookmarkButton } from "@/features/workspace/components/BookmarkButton";
import type { DiscoveryResult } from "@/types/discovery";
import {
  formatAuthors,
  formatDocType,
  formatSource,
  trustVariant,
} from "../utils/formatDiscovery";

interface DiscoveryPreviewModalProps {
  result: DiscoveryResult | null;
  onClose: () => void;
  projectId?: string;
}

export function DiscoveryPreviewModal({ result, onClose, projectId }: DiscoveryPreviewModalProps) {
  return (
    <Dialog open={result !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[90vh] max-w-3xl gap-0 overflow-hidden p-0">
        {result && (
          <>
            <div className="border-b border-border/60 bg-gradient-to-br from-primary/5 to-accent/5 px-6 py-5">
              <DialogHeader className="space-y-3 text-left">
                <div className="flex items-start gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[var(--radius-lg)] bg-primary text-primary-foreground">
                    <FileText className="h-5 w-5" />
                  </div>
                  <div className="min-w-0 space-y-2">
                    <DialogTitle className="font-display text-xl font-semibold leading-snug tracking-tight">
                      {result.title}
                    </DialogTitle>
                    <DialogDescription className="sr-only">
                      Preview for {result.title}
                    </DialogDescription>
                    <div className="flex flex-wrap gap-1.5">
                      <Badge variant="outline" size="sm" className="capitalize">
                        {formatSource(result.source)}
                      </Badge>
                      <Badge variant="secondary" size="sm" className="capitalize">
                        {formatDocType(result.document_type)}
                      </Badge>
                      {result.publication_date && (
                        <Badge variant="outline" size="sm">
                          {result.publication_date}
                        </Badge>
                      )}
                      {result.citation_count != null && (
                        <Badge variant="outline" size="sm">
                          {result.citation_count.toLocaleString()} citations
                        </Badge>
                      )}
                      <Badge variant={trustVariant(result.trust_score)} size="sm">
                        Trust {Math.round(result.trust_score * 100)}%
                      </Badge>
                      {formatAuthors(result.authors, 6) && (
                        <Badge variant="accent" size="sm">
                          {formatAuthors(result.authors, 6)}
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>
              </DialogHeader>
            </div>

            <div className="max-h-[calc(90vh-12rem)] overflow-y-auto px-6 py-5">
              {result.tags.length > 0 && (
                <div className="mb-4 flex flex-wrap gap-1.5">
                  {result.tags.map((tag) => (
                    <span
                      key={tag}
                      className="rounded-full border border-border/60 bg-muted/50 px-2.5 py-0.5 text-xs font-medium text-muted-foreground"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              )}

              {result.abstract ? (
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
                    Abstract
                  </h4>
                  <p className="text-sm leading-7 text-foreground">{result.abstract}</p>
                </div>
              ) : (
                <p className="text-sm text-muted-foreground">No abstract available for this resource.</p>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/60 bg-muted/20 px-6 py-4">
              <BookmarkButton
                projectId={projectId}
                targetType="discovery_result"
                targetId={result.external_id}
                title={result.title}
                summary={result.abstract}
                url={result.url}
                snapshot={{ result }}
                label="Bookmark"
              />
              <div className="flex gap-2">
                {result.pdf_url && (
                  <Button variant="outline" size="sm" asChild>
                    <a href={result.pdf_url} target="_blank" rel="noreferrer">
                      Open PDF
                    </a>
                  </Button>
                )}
                <Button size="sm" asChild>
                  <a href={result.url} target="_blank" rel="noreferrer">
                    <ExternalLink className="mr-1.5 h-3.5 w-3.5" />
                    View original
                  </a>
                </Button>
              </div>
            </div>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}
