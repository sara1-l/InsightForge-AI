import { Button } from "@/components/ui/button";
import { toast } from "@/components/feedback";
import { useCreateBookmark } from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";

export function BookmarkButton({
  projectId,
  documentId,
  targetType,
  targetId,
  title,
  summary,
  url,
  snapshot,
  label = "Bookmark",
}: {
  projectId?: string;
  documentId?: string;
  targetType: "chat_message" | "discovery_result" | "document" | "search_result";
  targetId: string;
  title: string;
  summary?: string | null;
  url?: string | null;
  snapshot?: Record<string, unknown>;
  label?: string;
}) {
  const createBookmark = useCreateBookmark();

  async function handleClick() {
    try {
      await createBookmark.mutateAsync({
        project_id: projectId,
        document_id: documentId,
        target_type: targetType,
        target_id: targetId,
        title,
        summary,
        url,
        snapshot,
      });
      toast.success("Bookmarked", title);
    } catch (error) {
      toast.error("Could not bookmark", getErrorMessage(error));
    }
  }

  return (
    <Button variant="outline" size="sm" onClick={() => void handleClick()} disabled={createBookmark.isPending}>
      {createBookmark.isPending ? "Saving..." : label}
    </Button>
  );
}
