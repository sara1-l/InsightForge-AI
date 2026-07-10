import { AlertTriangle, BookOpen, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { ReportContent, ReportSection } from "@/types/reports";
import { resolveDocumentTitle } from "../utils/reportContent";

interface ReportCitationSidebarProps {
  references: ReportContent["references"];
  activeSection: ReportSection | null;
  className?: string;
  open?: boolean;
  onClose?: () => void;
  variant?: "drawer" | "panel";
}

export function ReportCitationSidebar({
  references,
  activeSection,
  className,
  open = true,
  onClose,
  variant = "drawer",
}: ReportCitationSidebarProps) {
  const sectionCitations = activeSection?.cited_documents ?? [];
  const citedRefs = references.filter(
    (ref) =>
      sectionCitations.includes(ref.document_id) || sectionCitations.includes(ref.key)
  );

  const body = (
    <div className={cn("flex flex-col gap-4", className)}>
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <BookOpen className="h-4 w-4 text-secondary" />
          <h3 className="text-sm font-semibold tracking-tight text-foreground">Citations</h3>
        </div>
        {variant === "drawer" && onClose && (
          <Button variant="ghost" size="icon-sm" onClick={onClose} aria-label="Close citations">
            <X className="h-4 w-4" />
          </Button>
        )}
      </div>

      <div className="rounded-[var(--radius-lg)] border border-border/50 bg-muted/15 p-3">
        {activeSection ? (
          <div className="space-y-3">
            <p className="text-xs text-muted-foreground">
              Sources in{" "}
              <span className="font-medium text-foreground">{activeSection.title}</span>
            </p>
            {activeSection.disagreement_note && (
              <div className="flex gap-2 rounded-[var(--radius-md)] border border-warning/30 bg-warning/10 p-2.5 text-xs text-warning">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                {activeSection.disagreement_note}
              </div>
            )}
            {citedRefs.length === 0 && sectionCitations.length === 0 ? (
              <p className="text-xs text-muted-foreground">No citations in this section.</p>
            ) : (
              <ul className="space-y-2">
                {(citedRefs.length > 0
                  ? citedRefs
                  : sectionCitations.map((id) => ({
                      document_id: id,
                      document_title: id,
                      key: id,
                      formatted: id,
                    }))
                ).map((ref) => (
                  <li
                    key={ref.document_id}
                    className="rounded-[var(--radius-md)] border border-border/50 bg-white/80 px-3 py-2"
                  >
                    <p className="text-xs font-medium leading-snug text-foreground">
                      {ref.document_title || resolveDocumentTitle(ref.document_id, references)}
                    </p>
                    {"formatted" in ref && ref.formatted !== ref.document_title && (
                      <p className="mt-1 line-clamp-3 text-[0.7rem] leading-relaxed text-muted-foreground">
                        {ref.formatted}
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : (
          <p className="text-xs text-muted-foreground">Select a section to view its citations.</p>
        )}
      </div>

      <div>
        <h4 className="mb-2 text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
          All references
        </h4>
        {references.length === 0 ? (
          <p className="text-xs text-muted-foreground">No references yet.</p>
        ) : (
          <ol className="space-y-2">
            {references.map((ref, index) => (
              <li key={ref.key} className="flex gap-2 text-xs leading-relaxed text-muted-foreground">
                <Badge variant="outline" size="sm" className="h-5 shrink-0 px-1.5">
                  {index + 1}
                </Badge>
                <span>{ref.formatted}</span>
              </li>
            ))}
          </ol>
        )}
      </div>
    </div>
  );

  if (variant === "panel") {
    return body;
  }

  if (!open) return null;

  return (
    <>
      <button
        type="button"
        className="absolute inset-0 z-20 bg-primary/20 backdrop-blur-[1px]"
        aria-label="Close citations"
        onClick={onClose}
      />
      <aside className="absolute inset-y-0 right-0 z-30 flex w-[min(20rem,90%)] flex-col border-l border-border/60 bg-white/95 p-4 shadow-[var(--shadow-md)] backdrop-blur-md">
        <div className="min-h-0 flex-1 overflow-y-auto">{body}</div>
      </aside>
    </>
  );
}
