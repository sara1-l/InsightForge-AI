import { useMemo, useState } from "react";
import { Check, Loader2, Plus, Search, Sparkles, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type {
  CitationStyle,
  ReportType,
  ResearchReportListItem,
  WritingStyle,
} from "@/types/reports";
import {
  CITATION_STYLE_LABELS,
  REPORT_TYPE_LABELS,
  WRITING_STYLE_LABELS,
} from "@/types/reports";

interface ReportConfigSidebarProps {
  reportType: ReportType;
  citationStyle: CitationStyle;
  writingStyle: WritingStyle;
  customInstructions: string;
  useAllDocs: boolean;
  selectedDocIds: string[];
  completedDocs: { id: string; title: string }[];
  savedReports: ResearchReportListItem[];
  activeReportId: string | null;
  isGenerating: boolean;
  onReportTypeChange: (value: ReportType) => void;
  onCitationStyleChange: (value: CitationStyle) => void;
  onWritingStyleChange: (value: WritingStyle) => void;
  onCustomInstructionsChange: (value: string) => void;
  onUseAllDocsChange: (value: boolean) => void;
  onToggleDoc: (id: string) => void;
  onGenerate: () => void;
  onSelectReport: (id: string) => void;
}

export function ReportConfigSidebar({
  reportType,
  citationStyle,
  writingStyle,
  customInstructions,
  useAllDocs,
  selectedDocIds,
  completedDocs,
  savedReports,
  activeReportId,
  isGenerating,
  onReportTypeChange,
  onCitationStyleChange,
  onWritingStyleChange,
  onCustomInstructionsChange,
  onUseAllDocsChange,
  onToggleDoc,
  onGenerate,
  onSelectReport,
}: ReportConfigSidebarProps) {
  const [docQuery, setDocQuery] = useState("");

  const filteredDocs = useMemo(() => {
    const q = docQuery.trim().toLowerCase();
    if (!q) return completedDocs;
    return completedDocs.filter((doc) => doc.title.toLowerCase().includes(q));
  }, [completedDocs, docQuery]);

  return (
    <aside className="flex h-full flex-col gap-4 overflow-y-auto pr-1">
      <section className="rounded-[var(--radius-xl)] border border-border/50 bg-white/70 p-4 shadow-[var(--shadow-xs)]">
        <div className="mb-3 flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-secondary" />
          <h2 className="text-sm font-semibold tracking-tight text-foreground">Configuration</h2>
        </div>

        <div className="space-y-3">
          <SelectField
            label="Report type"
            value={reportType}
            onChange={onReportTypeChange}
            options={REPORT_TYPE_LABELS}
          />
          <SelectField
            label="Citation style"
            value={citationStyle}
            onChange={onCitationStyleChange}
            options={CITATION_STYLE_LABELS}
          />
          <SelectField
            label="Writing style"
            value={writingStyle}
            onChange={onWritingStyleChange}
            options={WRITING_STYLE_LABELS}
          />

          <label className="block space-y-1.5 text-sm">
            <span className="text-xs font-medium text-muted-foreground">Instructions</span>
            <textarea
              className="min-h-[64px] w-full resize-y rounded-[var(--radius-md)] border border-border/60 bg-white/90 px-3 py-2 text-sm focus:border-accent/50 focus:outline-none"
              value={customInstructions}
              onChange={(event) => onCustomInstructionsChange(event.target.value)}
              placeholder="Optional guidance…"
            />
          </label>

          <div className="space-y-2">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-medium text-muted-foreground">Sources</span>
              <button
                type="button"
                onClick={() => onUseAllDocsChange(!useAllDocs)}
                className={cn(
                  "rounded-full px-2.5 py-1 text-[0.65rem] font-semibold transition-colors",
                  useAllDocs
                    ? "bg-primary text-primary-foreground"
                    : "bg-muted text-muted-foreground hover:text-foreground"
                )}
              >
                {useAllDocs ? "All documents" : "Select documents"}
              </button>
            </div>

            {!useAllDocs && (
              <>
                <div className="relative">
                  <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
                  <input
                    value={docQuery}
                    onChange={(event) => setDocQuery(event.target.value)}
                    placeholder="Search documents…"
                    className="w-full rounded-[var(--radius-md)] border border-border/60 bg-white/90 py-1.5 pl-8 pr-3 text-xs focus:border-accent/50 focus:outline-none"
                  />
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {filteredDocs.map((doc) => {
                    const selected = selectedDocIds.includes(doc.id);
                    return (
                      <button
                        key={doc.id}
                        type="button"
                        onClick={() => onToggleDoc(doc.id)}
                        className={cn(
                          "inline-flex max-w-full items-center gap-1 rounded-full border px-2.5 py-1 text-[0.7rem] font-medium transition-colors",
                          selected
                            ? "border-primary/30 bg-primary/10 text-primary"
                            : "border-border/60 bg-white text-muted-foreground hover:border-accent/40 hover:text-foreground"
                        )}
                        title={doc.title}
                      >
                        {selected ? <Check className="h-3 w-3 shrink-0" /> : null}
                        <span className="truncate">{doc.title}</span>
                        {selected ? <X className="h-3 w-3 shrink-0 opacity-60" /> : null}
                      </button>
                    );
                  })}
                  {filteredDocs.length === 0 && (
                    <p className="text-xs text-muted-foreground">No matching documents.</p>
                  )}
                </div>

                {selectedDocIds.length > 0 && (
                  <p className="text-[0.65rem] text-muted-foreground">
                    {selectedDocIds.length} selected
                  </p>
                )}
              </>
            )}

            {useAllDocs && (
              <p className="text-xs text-muted-foreground">
                Using all {completedDocs.length} completed document
                {completedDocs.length === 1 ? "" : "s"}.
              </p>
            )}
          </div>

          <Button
            className="w-full"
            onClick={onGenerate}
            disabled={isGenerating || (!useAllDocs && selectedDocIds.length === 0)}
          >
            {isGenerating ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Generating…
              </>
            ) : (
              <>
                <Plus className="mr-2 h-4 w-4" />
                Generate report
              </>
            )}
          </Button>
        </div>
      </section>

      <section className="rounded-[var(--radius-xl)] border border-border/50 bg-white/70 p-4 shadow-[var(--shadow-xs)]">
        <h2 className="mb-2 text-sm font-semibold tracking-tight text-foreground">Saved reports</h2>
        <div className="space-y-1">
          {savedReports.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectReport(item.id)}
              className={cn(
                "w-full rounded-[var(--radius-md)] border px-2.5 py-2 text-left text-sm transition-colors",
                activeReportId === item.id
                  ? "border-primary/35 bg-primary/8"
                  : "border-transparent hover:bg-muted/50"
              )}
            >
              <div className="truncate text-xs font-medium leading-snug">{item.title}</div>
              <div className="mt-0.5 text-[0.65rem] text-muted-foreground">
                {REPORT_TYPE_LABELS[item.report_type]} · v{item.current_version_number}
              </div>
            </button>
          ))}
          {savedReports.length === 0 && (
            <p className="text-xs text-muted-foreground">No reports yet.</p>
          )}
        </div>
      </section>
    </aside>
  );
}

function SelectField<T extends string>({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: T;
  onChange: (value: T) => void;
  options: Record<T, string>;
}) {
  return (
    <label className="block space-y-1 text-sm">
      <span className="text-xs font-medium text-muted-foreground">{label}</span>
      <select
        className="w-full rounded-[var(--radius-md)] border border-border/60 bg-white/90 px-2.5 py-1.5 text-sm focus:border-accent/50 focus:outline-none"
        value={value}
        onChange={(event) => onChange(event.target.value as T)}
      >
        {Object.entries(options).map(([key, optionLabel]) => (
          <option key={key} value={key}>
            {optionLabel as string}
          </option>
        ))}
      </select>
    </label>
  );
}
