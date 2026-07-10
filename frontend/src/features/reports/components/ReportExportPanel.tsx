import { Download, FileCode2, FileJson, FileText, FileType, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { ExportFormat } from "@/types/reports";
import { EXPORT_FORMATS } from "@/types/reports";

const FORMAT_META: Record<
  ExportFormat,
  { label: string; description: string; icon: typeof FileText }
> = {
  pdf: { label: "PDF", description: "Print-ready document", icon: FileText },
  docx: { label: "DOCX", description: "Editable Word file", icon: FileType },
  markdown: { label: "Markdown", description: "Plain text source", icon: FileCode2 },
  html: { label: "HTML", description: "Web page export", icon: FileCode2 },
  json: { label: "JSON", description: "Structured data", icon: FileJson },
};

interface ReportExportPanelProps {
  onExport: (format: ExportFormat) => void;
  isExporting: boolean;
  className?: string;
}

export function ReportExportPanel({ onExport, isExporting, className }: ReportExportPanelProps) {
  return (
    <div className={cn("rounded-[var(--radius-xl)] border border-border/50 bg-white/70 p-4 shadow-[var(--shadow-xs)]", className)}>
      <div className="mb-3 flex items-center gap-2">
        <Download className="h-4 w-4 text-secondary" />
        <h3 className="text-sm font-semibold tracking-tight text-foreground">Export</h3>
      </div>
      <div className="grid grid-cols-2 gap-2">
        {EXPORT_FORMATS.map((format) => {
          const meta = FORMAT_META[format];
          const Icon = meta.icon;
          return (
            <Button
              key={format}
              type="button"
              variant="outline"
              size="sm"
              disabled={isExporting}
              onClick={() => onExport(format)}
              className="h-auto flex-col items-start gap-1 rounded-[var(--radius-lg)] px-3 py-2.5 text-left"
            >
              <span className="flex items-center gap-1.5 text-xs font-semibold">
                {isExporting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Icon className="h-3.5 w-3.5" />}
                {meta.label}
              </span>
              <span className="text-[0.65rem] font-normal text-muted-foreground">{meta.description}</span>
            </Button>
          );
        })}
      </div>
    </div>
  );
}
