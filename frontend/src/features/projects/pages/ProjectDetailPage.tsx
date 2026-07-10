import { useState } from "react";
import { useParams } from "react-router-dom";
import { FileText } from "lucide-react";
import { DeleteDialog, toast } from "@/components/feedback";
import { EmptyState, PageLoadingSkeleton, SectionTitle, Skeleton } from "@/design-system";
import { DocumentListItem } from "@/features/documents/components/DocumentListItem";
import { DocumentUpload } from "@/features/documents/components/DocumentUpload";
import { downloadDocument } from "@/features/documents/api";
import { useDeleteDocument, useDocuments } from "@/features/documents/hooks";
import { useProject } from "@/features/projects/hooks";
import { ProjectDashboard } from "@/features/projects/components/ProjectDashboard";
import { NoteEditorCard } from "@/features/workspace/components/NoteEditorCard";
import { TagManagerCard } from "@/features/workspace/components/TagManagerCard";
import { getErrorMessage } from "@/lib/api-client";

export function ProjectDetailPage() {
  const { id = "" } = useParams();
  const { data: project, isLoading: projectLoading, error: projectError } = useProject(id);
  const { data: documents, isLoading: docsLoading, error: docsError } = useDocuments(id);
  const deleteDocument = useDeleteDocument(id);
  const [deleteTarget, setDeleteTarget] = useState<{ id: string; title: string } | null>(null);

  async function handleDownload(projectId: string, documentId: string, filename: string) {
    try {
      const blob = await downloadDocument(projectId, documentId);
      const objectUrl = URL.createObjectURL(blob);
      const anchor = window.document.createElement("a");
      anchor.href = objectUrl;
      anchor.download = filename;
      anchor.click();
      URL.revokeObjectURL(objectUrl);
      toast.success("Download started", filename);
    } catch (err) {
      toast.error("Download failed", getErrorMessage(err));
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    try {
      await deleteDocument.mutateAsync(deleteTarget.id);
      toast.success("Document deleted", `"${deleteTarget.title}" was removed.`);
      setDeleteTarget(null);
    } catch (err) {
      toast.error("Could not delete document", getErrorMessage(err));
    }
  }

  if (projectLoading) return <PageLoadingSkeleton rows={4} />;
  if (projectError || !project) {
    return <p className="text-destructive">{getErrorMessage(projectError)}</p>;
  }

  return (
    <div className="space-y-6">
      <ProjectDashboard project={project} />

      <section className="space-y-4 border-t border-border/50 pt-6">
        <TagManagerCard targetType="project" targetId={id} projectId={id} />
        <DocumentUpload projectId={id} />
        <NoteEditorCard title="Workspace notes" sourceType="project" projectId={id} />

        <div className="space-y-3">
          <SectionTitle
            title="Documents"
            description={
              documents?.items.length
                ? `${documents.items.length} file${documents.items.length === 1 ? "" : "s"}`
                : undefined
            }
          />
          {docsError && (
            <p className="text-destructive">{getErrorMessage(docsError)}</p>
          )}

          {docsLoading && (
            <div className="space-y-2" aria-busy="true" aria-label="Loading documents">
              {Array.from({ length: 3 }).map((_, index) => (
                <Skeleton key={index} className="h-14 rounded-[var(--radius-lg)]" />
              ))}
            </div>
          )}

          {!docsLoading && documents?.items.length === 0 && (
            <EmptyState
              icon={FileText}
              title="No documents yet"
              description="Upload files to extract text, generate insights, and chat with your research."
            />
          )}

          <div className="space-y-2">
            {documents?.items.map((doc) => (
              <DocumentListItem
                key={doc.id}
                doc={doc}
                projectId={id}
                onDownload={() => handleDownload(id, doc.id, doc.original_filename)}
                onDelete={() => setDeleteTarget({ id: doc.id, title: doc.title })}
                deleteDisabled={deleteDocument.isPending}
              />
            ))}
          </div>
        </div>
      </section>

      <DeleteDialog
        open={!!deleteTarget}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
        title="Delete document"
        itemName={deleteTarget?.title}
        loading={deleteDocument.isPending}
        onConfirm={handleConfirmDelete}
      />
    </div>
  );
}
