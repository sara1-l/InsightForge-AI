import { StickyNote } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardIcon, CardTitle } from "@/components/ui/card";
import { useCreateNote, useNotes, useUpdateNote } from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";

export function NoteEditorCard({
  title,
  sourceType,
  projectId,
  documentId,
  chatMessageId,
}: {
  title: string;
  sourceType: "project" | "document" | "ai_response";
  projectId?: string;
  documentId?: string;
  chatMessageId?: string;
}) {
  const notesQuery = useNotes({
    project_id: projectId,
    document_id: documentId,
    chat_message_id: chatMessageId,
  });
  const createNote = useCreateNote();
  const updateNote = useUpdateNote();
  const note = useMemo(() => notesQuery.data?.[0] ?? null, [notesQuery.data]);
  const [draftTitle, setDraftTitle] = useState(title);
  const [draftContent, setDraftContent] = useState("");
  const [saveState, setSaveState] = useState("Saved");

  useEffect(() => {
    if (note) {
      setDraftTitle(note.title);
      setDraftContent(note.content);
    }
  }, [note]);

  useEffect(() => {
    if (!note) return;
    setSaveState("Saving...");
    const handle = window.setTimeout(async () => {
      try {
        await updateNote.mutateAsync({
          noteId: note.id,
          payload: { title: draftTitle, content: draftContent },
        });
        setSaveState("Saved");
      } catch {
        setSaveState("Save failed");
      }
    }, 700);
    return () => window.clearTimeout(handle);
  }, [draftTitle, draftContent, note, updateNote]);

  async function handleCreate() {
    try {
      const created = await createNote.mutateAsync({
        project_id: projectId,
        document_id: documentId,
        chat_message_id: chatMessageId,
        source_type: sourceType,
        title,
        content: "",
        format: "markdown",
      });
      setDraftTitle(created.title);
      setDraftContent(created.content);
    } catch {
      // shown below
    }
  }

  return (
    <Card hoverable>
      <CardHeader>
        <div className="flex items-center gap-3">
          <CardIcon icon={StickyNote} />
          <CardTitle>{title}</CardTitle>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {!note && (
          <Button onClick={() => void handleCreate()} disabled={createNote.isPending}>
            {createNote.isPending ? "Creating..." : "Create note"}
          </Button>
        )}
        {note && (
          <>
            <input
              value={draftTitle}
              onChange={(event) => setDraftTitle(event.target.value)}
              className="w-full rounded-[var(--radius-md)] border border-border/70 bg-white/60 px-3 py-2 text-sm focus:border-accent focus:outline-none"
              placeholder="Note title"
            />
            <textarea
              value={draftContent}
              onChange={(event) => setDraftContent(event.target.value)}
              className="min-h-[260px] w-full rounded-[var(--radius-md)] border border-border/70 bg-white/60 px-3 py-2 text-sm focus:border-accent focus:outline-none"
              placeholder={"# Key takeaways\n\n- Important point\n- [ ] Follow up"}
            />
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>{saveState}</span>
              <span>{new Date(note.updated_at).toLocaleString()}</span>
            </div>
          </>
        )}
        {(notesQuery.error || createNote.error || updateNote.error) && (
          <p className="text-sm text-destructive">
            {getErrorMessage(notesQuery.error || createNote.error || updateNote.error)}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
