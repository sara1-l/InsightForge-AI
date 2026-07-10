import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { EmptyState, PageHeader, PageLoadingSkeleton } from "@/design-system";
import { DocumentInsightsTab } from "@/features/insights/components/DocumentInsightsTab";
import { DocumentStatusBadge } from "@/features/documents/components/DocumentStatusBadge";
import { DocumentTrustBadges } from "@/features/documents/components/DocumentTrustBadges";
import { BookmarkButton } from "@/features/workspace/components/BookmarkButton";
import { NoteEditorCard } from "@/features/workspace/components/NoteEditorCard";
import { ReadingStatusCard } from "@/features/workspace/components/ReadingStatusCard";
import { TagManagerCard } from "@/features/workspace/components/TagManagerCard";
import {
  useDocument,
  useDocumentMetadata,
  useDocumentTables,
  useDocumentText,
  useProcessingLogs,
  useProcessingStatus,
} from "@/features/documents/hooks";
import { getErrorMessage } from "@/lib/api-client";
import { formatDate, formatFileSize } from "@/lib/utils";

type TabKey = "summary" | "insights" | "chat" | "tables" | "notes" | "bookmarks" | "metadata" | "version";

const TABS: { key: TabKey; label: string }[] = [
  { key: "summary", label: "Summary" },
  { key: "insights", label: "Insights" },
  { key: "chat", label: "Chat" },
  { key: "tables", label: "Tables" },
  { key: "notes", label: "Notes" },
  { key: "bookmarks", label: "Bookmarks" },
  { key: "metadata", label: "Metadata" },
  { key: "version", label: "Version" },
];

export function DocumentDetailPage() {
  const { projectId = "", documentId = "" } = useParams();
  const [activeTab, setActiveTab] = useState<TabKey>("summary");

  const { data: document, isLoading, error } = useDocument(projectId, documentId);
  const isCompleted = document?.status === "completed";

  const { data: processingStatus } = useProcessingStatus(projectId, documentId);
  const { data: logs } = useProcessingLogs(
    projectId,
    documentId,
    document?.status === "pending" || document?.status === "processing"
  );

  const textQuery = useDocumentText(projectId, documentId, activeTab === "chat" && !!isCompleted);
  const tablesQuery = useDocumentTables(
    projectId,
    documentId,
    activeTab === "tables" && !!isCompleted
  );
  const metadataQuery = useDocumentMetadata(
    projectId,
    documentId,
    activeTab === "metadata" && !!isCompleted
  );

  if (isLoading) return <PageLoadingSkeleton rows={5} />;
  if (error || !document) {
    return <p className="text-[var(--color-destructive)]">{getErrorMessage(error)}</p>;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        backHref={`/projects/${projectId}`}
        backLabel="← Back to project"
        title={document.title}
        description={document.original_filename}
        meta={
          <div className="flex flex-wrap items-center gap-2">
            <DocumentStatusBadge status={document.status} />
            <DocumentTrustBadges badges={document.trust_badges} compact />
          </div>
        }
        actions={
          isCompleted ? (
            <>
              <Button variant="outline" size="sm" asChild>
                <Link to={`/projects/${projectId}/documents/${documentId}/chat`}>
                  Chat with this document
                </Link>
              </Button>
              <BookmarkButton
                projectId={projectId}
                documentId={documentId}
                targetType="document"
                targetId={documentId}
                title={document.title}
                summary={document.original_filename}
                snapshot={{ document }}
              />
            </>
          ) : undefined
        }
      />

      <div className="grid gap-6 lg:grid-cols-[220px_1fr]">
        <aside className="space-y-3">
          <div className="rounded-[var(--radius-xl)] border border-border/50 bg-white/55 p-3">
            <p className="mb-2 text-xs font-semibold uppercase text-[var(--color-muted-foreground)]">
              Document Workspace
            </p>
            <div className="flex flex-col gap-1">
              {TABS.map((tab) => (
                <Button
                  key={tab.key}
                  variant={activeTab === tab.key ? "default" : "ghost"}
                  size="sm"
                  className="justify-start"
                  onClick={() => setActiveTab(tab.key)}
                >
                  {tab.label}
                </Button>
              ))}
            </div>
          </div>
          <ReadingStatusCard documentId={documentId} />
          <TagManagerCard
            targetType="document"
            targetId={documentId}
            projectId={projectId}
            documentId={documentId}
          />
        </aside>

        <div className="space-y-4">
      {activeTab === "summary" && (
        <div className="space-y-4">
          <Card hoverable>
            <CardHeader>
              <CardTitle>Document Summary</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <DocumentTrustBadges badges={document.trust_badges} />
              <div className="grid gap-3 sm:grid-cols-2">
              <OverviewItem label="Status" value={document.status} />
              <OverviewItem
                label="File type"
                value={String(document.metadata.document_type ?? document.mime_type)}
              />
              <OverviewItem label="Upload date" value={formatDate(document.created_at)} />
              <OverviewItem
                label="Extraction method"
                value={String(document.metadata.extraction_method ?? "—")}
              />
              <OverviewItem label="File size" value={formatFileSize(document.file_size)} />
              <OverviewItem
                label="Processing time"
                value={
                  document.metadata.processing_time
                    ? `${document.metadata.processing_time}s`
                    : "—"
                }
              />
              {document.metadata.sheet_count != null && (
                <OverviewItem
                  label="Sheets"
                  value={String(document.metadata.sheet_count)}
                />
              )}
              {Array.isArray(document.metadata.sheet_names) &&
                document.metadata.sheet_names.length > 0 && (
                  <OverviewItem
                    label="Sheet names"
                    value={(document.metadata.sheet_names as string[]).join(", ")}
                  />
                )}
              {document.metadata.row_count != null && (
                <OverviewItem label="Rows" value={String(document.metadata.row_count)} />
              )}
              {document.metadata.column_count != null && (
                <OverviewItem
                  label="Columns"
                  value={String(document.metadata.column_count)}
                />
              )}
              {document.error_message && (
                <div className="sm:col-span-2">
                  <OverviewItem label="Error" value={document.error_message} />
                </div>
              )}
              </div>
            </CardContent>
          </Card>

          <Card hoverable>
            <CardHeader>
              <CardTitle>Processing Logs</CardTitle>
            </CardHeader>
            <CardContent>
              {!logs?.items.length && (
                <EmptyState
                  title="No logs yet"
                  description="Processing activity will appear here as this document moves through the pipeline."
                  className="min-h-[160px]"
                />
              )}
              <div className="space-y-3">
                {logs?.items.map((log) => (
                  <div
                    key={log.id}
                    className="rounded-md border border-[var(--color-border)] p-3 text-sm"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-medium">{log.event_type.replaceAll("_", " ")}</span>
                      <span className="text-[var(--color-muted-foreground)]">
                        {formatDate(log.created_at)}
                      </span>
                    </div>
                    {log.message && (
                      <p className="mt-1 text-[var(--color-muted-foreground)]">{log.message}</p>
                    )}
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {processingStatus && !processingStatus.is_complete && (
            <p className="text-sm text-[var(--color-muted-foreground)]">
              Processing in progress… this page refreshes automatically.
            </p>
          )}
        </div>
      )}

      {activeTab === "insights" && (
        <DocumentInsightsTab
          projectId={projectId}
          documentId={documentId}
          isCompleted={!!isCompleted}
        />
      )}

      {activeTab === "chat" && (
        <Card hoverable>
          <CardHeader>
            <CardTitle>Document Chat</CardTitle>
          </CardHeader>
          <CardContent>
            <Button asChild>
              <Link to={`/projects/${projectId}/documents/${documentId}/chat`}>Open document chat</Link>
            </Button>
            {textQuery.data && (
              <pre className="mt-4 max-h-[380px] overflow-auto whitespace-pre-wrap rounded-md bg-[var(--color-muted)] p-4 text-sm">
                {textQuery.data.text}
              </pre>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "tables" && (
        <Card hoverable>
          <CardHeader>
            <CardTitle>Extracted Tables</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {!isCompleted && (
              <p className="text-[var(--color-muted-foreground)]">
                Tables will be available after processing completes.
              </p>
            )}
            {tablesQuery.isLoading && <p>Loading tables...</p>}
            {tablesQuery.error && (
              <p className="text-[var(--color-destructive)]">{getErrorMessage(tablesQuery.error)}</p>
            )}
            {tablesQuery.data?.tables.length === 0 && isCompleted && (
              <p className="text-[var(--color-muted-foreground)]">No tables extracted.</p>
            )}
            {tablesQuery.data?.tables.map((table, index) => (
              <div key={`${table.name}-${index}`} className="space-y-2">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h3 className="font-medium">{table.name}</h3>
                  {(table.row_count != null || table.column_count != null) && (
                    <p className="text-xs text-muted-foreground">
                      {table.row_count ?? table.rows.length} rows ·{" "}
                      {table.column_count ?? table.headers.length} columns
                    </p>
                  )}
                </div>
                <div className="overflow-x-auto rounded-md border border-[var(--color-border)]">
                  <table className="min-w-full text-sm">
                    <thead className="bg-[var(--color-muted)]">
                      <tr>
                        {table.headers.map((header) => (
                          <th key={header} className="px-3 py-2 text-left font-medium">
                            {header}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {table.rows.map((row, rowIndex) => (
                        <tr key={rowIndex} className="border-t border-[var(--color-border)]">
                          {row.map((cell, cellIndex) => (
                            <td key={cellIndex} className="px-3 py-2">
                              {cell}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {activeTab === "metadata" && (
        <Card hoverable>
          <CardHeader>
            <CardTitle>Metadata</CardTitle>
          </CardHeader>
          <CardContent>
            {!isCompleted && (
              <p className="text-[var(--color-muted-foreground)]">
                Metadata will be available after processing completes.
              </p>
            )}
            {metadataQuery.isLoading && <p>Loading metadata...</p>}
            {metadataQuery.error && (
              <p className="text-[var(--color-destructive)]">
                {getErrorMessage(metadataQuery.error)}
              </p>
            )}
            {metadataQuery.data && (
              <dl className="grid gap-3 sm:grid-cols-2">
                {Object.entries(metadataQuery.data.metadata).map(([key, value]) => (
                  <div key={key} className="rounded-md border border-[var(--color-border)] p-3">
                    <dt className="text-xs uppercase text-[var(--color-muted-foreground)]">
                      {key.replaceAll("_", " ")}
                    </dt>
                    <dd className="mt-1 text-sm">
                      {value != null && typeof value === "object" ? (
                        <pre className="whitespace-pre-wrap break-words font-sans text-sm">
                          {JSON.stringify(value, null, 2)}
                        </pre>
                      ) : (
                        String(value ?? "—")
                      )}
                    </dd>
                  </div>
                ))}
              </dl>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "notes" && (
        <NoteEditorCard
          title={`${document.title} notes`}
          sourceType="document"
          projectId={projectId}
          documentId={documentId}
        />
      )}

      {activeTab === "bookmarks" && (
        <Card hoverable>
          <CardHeader>
            <CardTitle>Bookmarks</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <BookmarkButton
              projectId={projectId}
              documentId={documentId}
              targetType="document"
              targetId={documentId}
              title={document.title}
              summary={document.original_filename}
              snapshot={{ document }}
              label="Bookmark document"
            />
          </CardContent>
        </Card>
      )}

      {activeTab === "version" && (
        <Card hoverable>
          <CardHeader>
            <CardTitle>Version</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-2">
            <OverviewItem label="Filename" value={document.original_filename} />
            <OverviewItem label="Status" value={document.status} />
            <OverviewItem label="Uploaded" value={formatDate(document.created_at)} />
            <OverviewItem label="Updated" value={formatDate(document.updated_at)} />
          </CardContent>
        </Card>
      )}
        </div>
      </div>
    </div>
  );
}

function OverviewItem({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-[var(--color-border)] p-3">
      <p className="text-xs uppercase text-[var(--color-muted-foreground)]">{label}</p>
      <p className="mt-1 text-sm capitalize">{value}</p>
    </div>
  );
}
