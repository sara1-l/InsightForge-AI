import { Download, ExternalLink, FileText, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { DocumentStatusBadge } from "@/features/documents/components/DocumentStatusBadge";
import { formatFileSize, formatFileType, formatShortDate } from "@/lib/utils";
import type { Document } from "@/types/document";

interface DocumentListItemProps {
  doc: Document;
  projectId: string;
  onDownload: () => void;
  onDelete: () => void;
  deleteDisabled?: boolean;
}

export function DocumentListItem({
  doc,
  projectId,
  onDownload,
  onDelete,
  deleteDisabled,
}: DocumentListItemProps) {
  const fileType = formatFileType(doc.mime_type, doc.original_filename);

  return (
    <article className="ds-card-surface group flex items-center gap-2.5 rounded-[var(--radius-lg)] border border-border/50 px-3 py-2 transition-all duration-200 hover:border-accent/25 hover:shadow-[var(--shadow-sm)] sm:gap-3">
      <div
        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[var(--radius-md)] bg-muted/70 text-secondary"
        aria-hidden
      >
        <FileText className="h-3.5 w-3.5" />
      </div>

      <div className="min-w-0 flex-1">
        <div className="flex min-w-0 items-center gap-2">
          <Link
            to={`/projects/${projectId}/documents/${doc.id}`}
            className="truncate text-sm font-medium text-foreground transition-colors hover:text-secondary"
          >
            {doc.title}
          </Link>
          <DocumentStatusBadge status={doc.status} />
        </div>
        <div className="mt-0.5 flex flex-wrap items-center gap-x-1.5 text-[0.7rem] text-muted-foreground">
          <span className="font-medium text-foreground/65">{fileType}</span>
          <span aria-hidden>·</span>
          <span>{formatFileSize(doc.file_size)}</span>
          <span aria-hidden>·</span>
          <time dateTime={doc.created_at}>{formatShortDate(doc.created_at)}</time>
        </div>
        {doc.error_message && (
          <p className="mt-0.5 truncate text-xs text-destructive">{doc.error_message}</p>
        )}
      </div>

      <div className="flex shrink-0 items-center gap-0.5 opacity-80 transition-opacity group-hover:opacity-100">
        <Button variant="ghost" size="icon-sm" asChild aria-label={`View ${doc.title}`}>
          <Link to={`/projects/${projectId}/documents/${doc.id}`}>
            <ExternalLink className="h-3.5 w-3.5" />
          </Link>
        </Button>
        <Button
          variant="ghost"
          size="icon-sm"
          onClick={onDownload}
          aria-label={`Download ${doc.title}`}
        >
          <Download className="h-3.5 w-3.5" />
        </Button>
        <Button
          variant="ghost"
          size="icon-sm"
          onClick={onDelete}
          disabled={deleteDisabled}
          className="text-destructive hover:bg-destructive/10 hover:text-destructive"
          aria-label={`Delete ${doc.title}`}
        >
          <Trash2 className="h-3.5 w-3.5" />
        </Button>
      </div>
    </article>
  );
}
