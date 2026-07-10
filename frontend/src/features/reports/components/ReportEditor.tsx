import { cn } from "@/lib/utils";
import type { ReportSection } from "@/types/reports";

interface ReportEditorProps {
  title: string;
  abstract: string;
  sections: ReportSection[];
  activeSectionId: string | null;
  onTitleChange: (value: string) => void;
  onAbstractChange: (value: string) => void;
  onSectionTitleChange: (sectionId: string, value: string) => void;
  onSectionContentChange: (sectionId: string, value: string) => void;
  onActiveSectionChange: (sectionId: string) => void;
  className?: string;
}

export function ReportEditor({
  title,
  abstract,
  sections,
  activeSectionId,
  onTitleChange,
  onAbstractChange,
  onSectionTitleChange,
  onSectionContentChange,
  onActiveSectionChange,
  className,
}: ReportEditorProps) {
  return (
    <div className={cn("report-editor", className)}>
      <div className="mx-auto max-w-[46rem] space-y-6 px-4 py-6 md:px-8 md:py-8">
        <input
          value={title}
          onChange={(event) => onTitleChange(event.target.value)}
          placeholder="Untitled report"
          className="w-full border-0 bg-transparent text-3xl font-semibold tracking-tight text-foreground placeholder:text-muted-foreground/50 focus:outline-none md:text-4xl"
        />

        <div
          data-section-id="__abstract__"
          className={cn(
            "rounded-[var(--radius-lg)] border border-transparent px-3 py-2 transition-colors",
            activeSectionId === "__abstract__" && "border-accent/30 bg-accent/5"
          )}
          onFocus={() => onActiveSectionChange("__abstract__")}
        >
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
            Abstract
          </p>
          <textarea
            value={abstract}
            onChange={(event) => onAbstractChange(event.target.value)}
            onFocus={() => onActiveSectionChange("__abstract__")}
            placeholder="Write a concise abstract..."
            rows={4}
            className="w-full resize-none border-0 bg-transparent text-[0.95rem] leading-7 text-foreground placeholder:text-muted-foreground/50 focus:outline-none"
          />
        </div>

        {sections.map((section) => (
          <div
            key={section.section_id}
            data-section-id={section.section_id}
            className={cn(
              "group rounded-[var(--radius-lg)] border border-transparent px-3 py-2 transition-colors hover:border-border/40 hover:bg-white/50",
              activeSectionId === section.section_id && "border-accent/30 bg-white/80 shadow-[var(--shadow-xs)]"
            )}
            onFocus={() => onActiveSectionChange(section.section_id)}
          >
            <input
              value={section.title}
              onChange={(event) => onSectionTitleChange(section.section_id, event.target.value)}
              onFocus={() => onActiveSectionChange(section.section_id)}
              className="mb-2 w-full border-0 bg-transparent text-xl font-semibold tracking-tight text-foreground focus:outline-none"
            />
            <textarea
              value={section.content}
              onChange={(event) => onSectionContentChange(section.section_id, event.target.value)}
              onFocus={() => onActiveSectionChange(section.section_id)}
              placeholder="Start writing this section..."
              rows={10}
              className="w-full resize-y border-0 bg-transparent font-[inherit] text-[0.95rem] leading-7 text-foreground placeholder:text-muted-foreground/50 focus:outline-none"
            />
          </div>
        ))}
      </div>
    </div>
  );
}
