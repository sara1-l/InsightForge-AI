import { Tags } from "lucide-react";
import { useState } from "react";
import { toast } from "@/components/feedback";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardIcon, CardTitle } from "@/components/ui/card";
import {
  useCreateTag,
  useCreateTagAssignment,
  useTagAssignments,
  useTags,
} from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";

export function TagManagerCard({
  targetType,
  targetId,
  projectId,
  documentId,
}: {
  targetType: "project" | "document";
  targetId: string;
  projectId?: string;
  documentId?: string;
}) {
  const tagsQuery = useTags();
  const assignmentsQuery = useTagAssignments({
    project_id: targetType === "project" ? projectId : undefined,
    document_id: targetType === "document" ? documentId : undefined,
  });
  const createTag = useCreateTag();
  const assignTag = useCreateTagAssignment();
  const [newTagName, setNewTagName] = useState("");
  const assignedTagIds = new Set(assignmentsQuery.data?.map((item) => item.tag_id) ?? []);

  async function handleCreateTag() {
    if (!newTagName.trim()) return;
    try {
      const tag = await createTag.mutateAsync({ name: newTagName.trim() });
      await assignTag.mutateAsync({
        tag_id: tag.id,
        target_type: targetType,
        target_id: targetId,
        project_id: projectId,
        document_id: documentId,
      });
      setNewTagName("");
      toast.success("Tag added", `"${tag.name}" was assigned.`);
    } catch (error) {
      toast.error("Could not add tag", getErrorMessage(error));
    }
  }

  async function handleAssign(tagId: string) {
    try {
      await assignTag.mutateAsync({
        tag_id: tagId,
        target_type: targetType,
        target_id: targetId,
        project_id: projectId,
        document_id: documentId,
      });
      toast.success("Tag assigned");
    } catch (error) {
      toast.error("Could not assign tag", getErrorMessage(error));
    }
  }

  return (
    <Card hoverable>
      <CardHeader>
        <div className="flex items-center gap-3">
          <CardIcon icon={Tags} />
          <CardTitle>Tags</CardTitle>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex gap-2">
          <input
            value={newTagName}
            onChange={(event) => setNewTagName(event.target.value)}
            placeholder="Add tag"
            className="flex-1 rounded-[var(--radius-md)] border border-border/70 bg-white/60 px-3 py-2 text-sm transition-colors focus:border-accent focus:outline-none"
          />
          <Button onClick={() => void handleCreateTag()} disabled={createTag.isPending || !newTagName.trim()}>
            Add
          </Button>
        </div>
        <div className="flex flex-wrap gap-2">
          {tagsQuery.data?.map((tag) => (
            <button
              key={tag.id}
              type="button"
              disabled={assignedTagIds.has(tag.id)}
              onClick={() => void handleAssign(tag.id)}
              className="rounded-full border border-border/70 bg-white/50 px-3 py-1 text-xs transition-all hover:-translate-y-0.5 hover:shadow-[var(--shadow-xs)] disabled:opacity-50"
            >
              {tag.name}
            </button>
          ))}
          {!tagsQuery.data?.length && (
            <p className="text-sm text-muted-foreground">No tags yet.</p>
          )}
        </div>
        {(tagsQuery.error || assignmentsQuery.error || assignTag.error || createTag.error) && (
          <p className="text-sm text-destructive">
            {getErrorMessage(tagsQuery.error || assignmentsQuery.error || assignTag.error || createTag.error)}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
