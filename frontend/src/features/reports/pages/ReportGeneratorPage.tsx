import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { FileText } from "lucide-react";
import { LoadingDialog, toast } from "@/components/feedback";
import { Skeleton } from "@/design-system";
import { useDocuments } from "@/features/documents/hooks";
import { useProject } from "@/features/projects/hooks";
import { ReportCitationSidebar } from "@/features/reports/components/ReportCitationSidebar";
import { ReportConfigSidebar } from "@/features/reports/components/ReportConfigSidebar";
import { ReportDocumentViewer } from "@/features/reports/components/ReportDocumentViewer";
import { ReportEditor } from "@/features/reports/components/ReportEditor";
import { ReportOutline } from "@/features/reports/components/ReportOutline";
import { ReportWorkspaceToolbar } from "@/features/reports/components/ReportWorkspaceToolbar";
import {
  useExportResearchReport,
  useGenerateReport,
  useProjectReports,
  useRegenerateReport,
  useReport,
  useUpdateReport,
} from "@/features/reports/hooks";
import { buildDocumentMarkdown, effectiveSections } from "@/features/reports/utils/reportContent";
import { getErrorMessage } from "@/lib/api-client";
import type {
  CitationStyle,
  ExportFormat,
  ReportSection,
  ReportType,
  WritingStyle,
} from "@/types/reports";

type ViewMode = "edit" | "preview";

export function ReportGeneratorPage() {
  const { id: projectId = "" } = useParams();
  const { data: project } = useProject(projectId);
  const { data: documents } = useDocuments(projectId);
  const reportsQuery = useProjectReports(projectId);
  const generate = useGenerateReport(projectId);

  const [reportType, setReportType] = useState<ReportType>("literature_review");
  const [citationStyle, setCitationStyle] = useState<CitationStyle>("ieee");
  const [writingStyle, setWritingStyle] = useState<WritingStyle>("academic");
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [useAllDocs, setUseAllDocs] = useState(true);
  const [customInstructions, setCustomInstructions] = useState("");
  const [activeReportId, setActiveReportId] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<ViewMode>("preview");
  const [outlineOpen, setOutlineOpen] = useState(false);
  const [citationsOpen, setCitationsOpen] = useState(false);

  const reportQuery = useReport(activeReportId);
  const updateReport = useUpdateReport(activeReportId ?? "", projectId);
  const regenerate = useRegenerateReport(activeReportId ?? "", projectId);
  const exportReport = useExportResearchReport(activeReportId ?? "");

  const completedDocs = documents?.items.filter((doc) => doc.status === "completed") ?? [];
  const version = reportQuery.data?.current_version;
  const baseContent = version?.content;
  const editedContent = version?.edited_content;

  const [draftTitle, setDraftTitle] = useState("");
  const [draftAbstract, setDraftAbstract] = useState("");
  const [draftSections, setDraftSections] = useState<ReportSection[]>([]);
  const [saveState, setSaveState] = useState("Saved");
  const [activeSectionId, setActiveSectionId] = useState<string | null>(null);

  const previewSections = useMemo(
    () => effectiveSections(baseContent, editedContent),
    [baseContent, editedContent]
  );

  const references = baseContent?.references ?? [];
  const activeSection =
    activeSectionId && !activeSectionId.startsWith("__")
      ? draftSections.find((section) => section.section_id === activeSectionId) ?? null
      : draftSections[0] ?? null;

  useEffect(() => {
    if (!baseContent) return;
    setDraftTitle(editedContent?.title ?? baseContent.title);
    setDraftAbstract(editedContent?.abstract ?? baseContent.abstract ?? "");
    setDraftSections(previewSections);
    if (!activeSectionId) {
      setActiveSectionId(previewSections[0]?.section_id ?? "__abstract__");
    }
  }, [baseContent, editedContent, previewSections, activeSectionId]);

  useEffect(() => {
    if (!activeReportId || !baseContent) return;
    setSaveState("Saving…");
    const handle = window.setTimeout(async () => {
      try {
        await updateReport.mutateAsync({
          title: draftTitle,
          abstract: draftAbstract,
          sections: draftSections,
        });
        setSaveState("Saved");
      } catch {
        setSaveState("Save failed");
      }
    }, 900);
    return () => window.clearTimeout(handle);
  }, [draftTitle, draftAbstract, draftSections, activeReportId, baseContent, updateReport]);

  useEffect(() => {
    if (!activeSectionId || activeSectionId.startsWith("__")) return;
    const node = document.querySelector(`[data-section-id="${activeSectionId}"]`);
    node?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [activeSectionId]);

  function toggleDoc(id: string) {
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
    setUseAllDocs(false);
  }

  async function handleGenerate() {
    try {
      const result = await generate.mutateAsync({
        report_type: reportType,
        citation_style: citationStyle,
        writing_style: writingStyle,
        document_ids: useAllDocs ? undefined : selectedDocIds,
        custom_instructions: customInstructions || undefined,
      });
      setActiveReportId(result.id);
      setViewMode("preview");
      toast.success("Report generated");
    } catch (err) {
      toast.error("Generation failed", getErrorMessage(err));
    }
  }

  async function handleRegenerate() {
    if (!activeReportId) return;
    try {
      await regenerate.mutateAsync({
        citation_style: citationStyle,
        writing_style: writingStyle,
        custom_instructions: customInstructions || undefined,
      });
      toast.success("Report regenerated");
    } catch (err) {
      toast.error("Regeneration failed", getErrorMessage(err));
    }
  }

  async function handleExport(format: ExportFormat) {
    if (!activeReportId) return;
    try {
      const blob = await exportReport.mutateAsync(format);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `${draftTitle || "report"}.${format === "markdown" ? "md" : format}`;
      anchor.click();
      URL.revokeObjectURL(url);
      toast.success("Export ready", `Downloaded as ${format.toUpperCase()}.`);
    } catch (err) {
      toast.error("Export failed", getErrorMessage(err));
    }
  }

  async function handleCopy() {
    try {
      const markdown = buildDocumentMarkdown(
        draftTitle,
        draftAbstract,
        draftSections,
        references
      );
      await navigator.clipboard.writeText(markdown);
      toast.success("Copied", "Report markdown copied to clipboard.");
    } catch (err) {
      toast.error("Copy failed", getErrorMessage(err));
    }
  }

  function updateSectionContent(sectionId: string, content: string) {
    setDraftSections((prev) =>
      prev.map((section) =>
        section.section_id === sectionId ? { ...section, content } : section
      )
    );
  }

  function updateSectionTitle(sectionId: string, title: string) {
    setDraftSections((prev) =>
      prev.map((section) =>
        section.section_id === sectionId ? { ...section, title } : section
      )
    );
  }

  const savedReports = reportsQuery.data?.items ?? [];
  const hasActiveReport = Boolean(activeReportId && version);

  return (
    <div className="report-workspace flex h-[calc(100dvh-7.5rem)] flex-col gap-4 overflow-hidden">
      <header className="shrink-0">
        <Link
          to={`/projects/${projectId}`}
          className="text-xs font-medium text-muted-foreground hover:text-foreground"
        >
          ← Back to project
        </Link>
        <div className="mt-1 flex flex-wrap items-end justify-between gap-2">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight text-foreground">AI Reports</h1>
            <p className="text-sm text-muted-foreground">
              {project?.name ?? "Project"} — configure on the left, read on the right
            </p>
          </div>
          {version?.quality_report && (
            <p className="text-xs text-muted-foreground">
              Confidence {String(version.quality_report.confidence)} ·{" "}
              {String(version.quality_report.document_count)} docs ·{" "}
              {String(version.quality_report.chunk_count)} chunks
            </p>
          )}
        </div>
      </header>

      <div className="grid min-h-0 flex-1 gap-4 lg:grid-cols-[minmax(16rem,28%)_minmax(0,1fr)]">
        <div className="min-h-0 overflow-hidden">
          <ReportConfigSidebar
            reportType={reportType}
            citationStyle={citationStyle}
            writingStyle={writingStyle}
            customInstructions={customInstructions}
            useAllDocs={useAllDocs}
            selectedDocIds={selectedDocIds}
            completedDocs={completedDocs}
            savedReports={savedReports}
            activeReportId={activeReportId}
            isGenerating={generate.isPending}
            onReportTypeChange={setReportType}
            onCitationStyleChange={setCitationStyle}
            onWritingStyleChange={setWritingStyle}
            onCustomInstructionsChange={setCustomInstructions}
            onUseAllDocsChange={setUseAllDocs}
            onToggleDoc={toggleDoc}
            onGenerate={() => void handleGenerate()}
            onSelectReport={(id) => {
              setActiveReportId(id);
              setViewMode("preview");
            }}
          />
        </div>

        <section className="relative flex min-h-0 min-w-0 flex-col overflow-hidden rounded-[var(--radius-xl)] border border-border/50 bg-white/50 shadow-[var(--shadow-sm)]">
          {!hasActiveReport && !reportQuery.isLoading && (
            <div className="flex flex-1 flex-col items-center justify-center px-8 py-16 text-center">
              <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-[var(--radius-xl)] bg-primary/10 text-primary">
                <FileText className="h-7 w-7" />
              </div>
              <h2 className="text-lg font-semibold tracking-tight text-foreground">
                Your report appears here
              </h2>
              <p className="mt-2 max-w-md text-sm leading-relaxed text-muted-foreground">
                Choose a report type and sources on the left, then generate. The preview becomes your
                primary reading surface.
              </p>
            </div>
          )}

          {activeReportId && reportQuery.isLoading && (
            <div className="space-y-3 p-6" aria-busy="true">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-8 w-1/3" />
              <Skeleton className="h-64 w-full rounded-[var(--radius-lg)]" />
            </div>
          )}

          {hasActiveReport && (
            <>
              <ReportWorkspaceToolbar
                saveState={saveState}
                viewMode={viewMode}
                isExporting={exportReport.isPending}
                isRegenerating={regenerate.isPending}
                onViewModeChange={setViewMode}
                onToggleOutline={() => {
                  setOutlineOpen((open) => !open);
                  setCitationsOpen(false);
                }}
                onToggleCitations={() => {
                  setCitationsOpen((open) => !open);
                  setOutlineOpen(false);
                }}
                onRegenerate={() => void handleRegenerate()}
                onExport={(format) => void handleExport(format)}
                onCopy={() => void handleCopy()}
                onDownloadPdf={() => void handleExport("pdf")}
              />

              <div className="relative min-h-0 flex-1 overflow-y-auto">
                {viewMode === "preview" ? (
                  <ReportDocumentViewer
                    title={draftTitle}
                    abstract={draftAbstract}
                    sections={draftSections}
                    references={references}
                    activeSectionId={activeSectionId}
                  />
                ) : (
                  <div className="bg-white/80">
                    <ReportEditor
                      title={draftTitle}
                      abstract={draftAbstract}
                      sections={draftSections}
                      activeSectionId={activeSectionId}
                      onTitleChange={setDraftTitle}
                      onAbstractChange={setDraftAbstract}
                      onSectionTitleChange={updateSectionTitle}
                      onSectionContentChange={updateSectionContent}
                      onActiveSectionChange={setActiveSectionId}
                    />
                  </div>
                )}
              </div>

              <ReportOutline
                open={outlineOpen}
                onClose={() => setOutlineOpen(false)}
                sections={draftSections}
                activeSectionId={activeSectionId}
                onSelect={setActiveSectionId}
                hasAbstract={Boolean(draftAbstract.trim())}
                hasReferences={references.length > 0}
              />

              <ReportCitationSidebar
                open={citationsOpen}
                onClose={() => setCitationsOpen(false)}
                references={references}
                activeSection={activeSection}
              />
            </>
          )}
        </section>
      </div>

      <LoadingDialog
        open={generate.isPending || regenerate.isPending}
        title={regenerate.isPending ? "Regenerating report" : "Generating report"}
        description="Synthesizing sections and citations from your documents…"
      />
    </div>
  );
}
