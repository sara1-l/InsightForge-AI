import { ReportMarkdown } from "./ReportMarkdown";
import type { ReportContent, ReportSection } from "@/types/reports";
import { buildDocumentMarkdown } from "../utils/reportContent";
import { cn } from "@/lib/utils";

interface ReportDocumentViewerProps {
  title: string;
  abstract: string;
  sections: ReportSection[];
  references: ReportContent["references"];
  activeSectionId: string | null;
  className?: string;
}

export function ReportDocumentViewer({
  title,
  abstract,
  sections,
  references,
  activeSectionId,
  className,
}: ReportDocumentViewerProps) {
  const markdown = buildDocumentMarkdown(title, abstract, sections, references);

  return (
    <div className={cn("bg-[#f4f7f5]", className)}>
      <article className="report-document-viewer mx-auto min-h-full max-w-[42rem] bg-white px-8 py-12 shadow-[0_1px_3px_rgba(5,31,32,0.06)] sm:px-12 sm:py-14 md:px-16 md:py-16">
        <header className="mb-10 border-b border-border/40 pb-8">
          <p className="text-[0.7rem] font-semibold uppercase tracking-[0.16em] text-muted-foreground">
            Research report
          </p>
          <h1 className="mt-3 text-[1.75rem] font-semibold leading-tight tracking-tight text-foreground sm:text-[2rem]">
            {title || "Untitled report"}
          </h1>
        </header>

        <div
          data-section-id="__abstract__"
          className={activeSectionId === "__abstract__" ? "report-section-active" : undefined}
        >
          {abstract.trim() && (
            <section className="mb-10">
              <h2 className="mb-3 text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
                Abstract
              </h2>
              <p className="text-[1.02rem] leading-8 text-foreground/90">{abstract}</p>
            </section>
          )}
        </div>

        {sections.map((section) => (
          <section
            key={section.section_id}
            id={`section-${section.section_id}`}
            data-section-id={section.section_id}
            className={`mb-10 scroll-mt-24 ${activeSectionId === section.section_id ? "report-section-active" : ""}`}
          >
            <h2 className="mb-4 text-xl font-semibold tracking-tight text-foreground">
              {section.title}
            </h2>
            <div className="prose-report text-[1.02rem] leading-8 text-foreground/90">
              <ReportMarkdown content={section.content} />
            </div>
            {section.disagreement_note && (
              <blockquote className="mt-5 border-l-[3px] border-warning/50 bg-warning/10 px-4 py-3 text-sm leading-relaxed text-warning">
                {section.disagreement_note}
              </blockquote>
            )}
          </section>
        ))}

        {references.length > 0 && (
          <section
            data-section-id="__references__"
            className={`border-t border-border/40 pt-10 ${activeSectionId === "__references__" ? "report-section-active" : ""}`}
          >
            <h2 className="mb-5 text-xl font-semibold tracking-tight text-foreground">References</h2>
            <ol className="space-y-3">
              {references.map((ref, index) => (
                <li key={ref.key} className="flex gap-3 text-[0.95rem] leading-7 text-foreground/85">
                  <span className="shrink-0 font-medium text-muted-foreground">[{index + 1}]</span>
                  <span>{ref.formatted}</span>
                </li>
              ))}
            </ol>
          </section>
        )}

        <div className="sr-only" aria-hidden>
          <ReportMarkdown content={markdown} />
        </div>
      </article>
    </div>
  );
}
