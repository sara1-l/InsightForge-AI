import {
  BookOpen,
  Copy,
  Download,
  Eye,
  FileCode2,
  FileJson,
  FileText,
  FileType,
  ListTree,
  Loader2,
  Pencil,
  RefreshCw,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dropdown,
  DropdownContent,
  DropdownItem,
  DropdownLabel,
  DropdownSeparator,
  DropdownTrigger,
} from "@/design-system";
import { cn } from "@/lib/utils";
import type { ExportFormat } from "@/types/reports";
import { EXPORT_FORMATS } from "@/types/reports";

const FORMAT_META: Record<
  ExportFormat,
  { label: string; icon: typeof FileText }
> = {
  pdf: { label: "PDF", icon: FileText },
  docx: { label: "DOCX", icon: FileType },
  markdown: { label: "Markdown", icon: FileCode2 },
  html: { label: "HTML", icon: FileCode2 },
  json: { label: "JSON", icon: FileJson },
};

type ViewMode = "edit" | "preview";

interface ReportWorkspaceToolbarProps {
  saveState: string;
  viewMode: ViewMode;
  isExporting: boolean;
  isRegenerating: boolean;
  onViewModeChange: (mode: ViewMode) => void;
  onToggleOutline: () => void;
  onToggleCitations: () => void;
  onRegenerate: () => void;
  onExport: (format: ExportFormat) => void;
  onCopy: () => void;
  onDownloadPdf: () => void;
  className?: string;
}

export function ReportWorkspaceToolbar({
  saveState,
  viewMode,
  isExporting,
  isRegenerating,
  onViewModeChange,
  onToggleOutline,
  onToggleCitations,
  onRegenerate,
  onExport,
  onCopy,
  onDownloadPdf,
  className,
}: ReportWorkspaceToolbarProps) {
  return (
    <div
      className={cn(
        "sticky top-0 z-10 flex flex-wrap items-center justify-between gap-2 border-b border-border/50 bg-white/90 px-3 py-2.5 backdrop-blur-md",
        className
      )}
    >
      <div className="flex flex-wrap items-center gap-1.5">
        <Button variant="ghost" size="sm" onClick={onToggleOutline} aria-label="Toggle outline">
          <ListTree className="h-4 w-4" />
          <span className="hidden sm:inline">Outline</span>
        </Button>
        <Button variant="ghost" size="sm" onClick={onToggleCitations} aria-label="Toggle citations">
          <BookOpen className="h-4 w-4" />
          <span className="hidden sm:inline">Citations</span>
        </Button>

        <div className="mx-1 hidden h-5 w-px bg-border/70 sm:block" />

        <div className="flex rounded-[var(--radius-md)] border border-border/60 bg-muted/20 p-0.5">
          <button
            type="button"
            onClick={() => onViewModeChange("preview")}
            className={cn(
              "inline-flex items-center gap-1.5 rounded-[calc(var(--radius-md)-2px)] px-2.5 py-1 text-xs font-medium transition-colors",
              viewMode === "preview"
                ? "bg-white text-foreground shadow-[var(--shadow-xs)]"
                : "text-muted-foreground hover:text-foreground"
            )}
          >
            <Eye className="h-3.5 w-3.5" />
            Preview
          </button>
          <button
            type="button"
            onClick={() => onViewModeChange("edit")}
            className={cn(
              "inline-flex items-center gap-1.5 rounded-[calc(var(--radius-md)-2px)] px-2.5 py-1 text-xs font-medium transition-colors",
              viewMode === "edit"
                ? "bg-white text-foreground shadow-[var(--shadow-xs)]"
                : "text-muted-foreground hover:text-foreground"
            )}
          >
            <Pencil className="h-3.5 w-3.5" />
            Edit
          </button>
        </div>

        <Badge
          variant={
            saveState === "Saved" ? "success" : saveState === "Save failed" ? "destructive" : "outline"
          }
          size="sm"
        >
          {saveState}
        </Badge>
      </div>

      <div className="flex flex-wrap items-center gap-1.5">
        <Button
          variant="ghost"
          size="sm"
          onClick={onRegenerate}
          disabled={isRegenerating}
          aria-label="Regenerate report"
        >
          {isRegenerating ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <RefreshCw className="h-4 w-4" />
          )}
          <span className="hidden md:inline">Regenerate</span>
        </Button>

        <Button variant="outline" size="sm" onClick={onCopy} aria-label="Copy report">
          <Copy className="h-4 w-4" />
          <span className="hidden sm:inline">Copy</span>
        </Button>

        <Button variant="outline" size="sm" onClick={onDownloadPdf} disabled={isExporting}>
          {isExporting ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Download className="h-4 w-4" />
          )}
          <span className="hidden sm:inline">Download</span>
        </Button>

        <Dropdown>
          <DropdownTrigger asChild>
            <Button size="sm" disabled={isExporting}>
              <FileText className="h-4 w-4" />
              Export
            </Button>
          </DropdownTrigger>
          <DropdownContent align="end" className="w-44">
            <DropdownLabel>Export format</DropdownLabel>
            <DropdownSeparator />
            {EXPORT_FORMATS.map((format) => {
              const meta = FORMAT_META[format];
              const Icon = meta.icon;
              return (
                <DropdownItem key={format} onSelect={() => onExport(format)}>
                  <Icon className="mr-2 inline h-3.5 w-3.5" />
                  {meta.label}
                </DropdownItem>
              );
            })}
          </DropdownContent>
        </Dropdown>
      </div>
    </div>
  );
}
