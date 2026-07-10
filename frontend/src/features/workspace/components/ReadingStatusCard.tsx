import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { MiniBarChart, Skeleton } from "@/design-system";
import { useReadingStatus, useUpdateReadingStatus } from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";

const OPTIONS = [
  { value: "not_started", label: "Not Started", progress: 0 },
  { value: "reading", label: "Reading", progress: 50 },
  { value: "completed", label: "Completed", progress: 100 },
] as const;

export function ReadingStatusCard({ documentId }: { documentId: string }) {
  const statusQuery = useReadingStatus(documentId);
  const updateStatus = useUpdateReadingStatus(documentId);
  const status = statusQuery.data;

  async function handleChange(value: string) {
    const option = OPTIONS.find((item) => item.value === value);
    if (!option) return;
    await updateStatus.mutateAsync({
      status: option.value,
      progress_percent: option.progress,
    });
  }

  return (
    <Card hoverable padding="sm">
      <CardHeader className="p-0 pb-3">
        <CardTitle className="text-base">Reading Progress</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 p-0">
        {statusQuery.isLoading && <Skeleton className="h-20 w-full rounded-[var(--radius-md)]" />}
        {status && (
          <>
            <select
              value={status.status}
              onChange={(event) => void handleChange(event.target.value)}
              className="w-full rounded-[var(--radius-md)] border border-border/70 bg-white/60 px-3 py-2 text-sm focus:border-accent focus:outline-none"
            >
              {OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <div>
              <div className="mb-2 flex justify-between text-xs text-muted-foreground">
                <span className="capitalize">{status.status.replaceAll("_", " ")}</span>
                <span>{status.progress_percent}%</span>
              </div>
              <div className="h-2 rounded-full bg-muted">
                <div
                  className="h-2 rounded-full bg-accent transition-all duration-500"
                  style={{ width: `${status.progress_percent}%` }}
                />
              </div>
              <MiniBarChart value={status.progress_percent} className="mt-3 h-6" tone="primary" />
            </div>
          </>
        )}
        {(statusQuery.error || updateStatus.error) && (
          <p className="text-sm text-destructive">
            {getErrorMessage(statusQuery.error || updateStatus.error)}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
