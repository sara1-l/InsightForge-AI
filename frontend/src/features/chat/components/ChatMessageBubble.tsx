import {
  Bot,
  Check,
  Copy,
  Pin,
  RefreshCw,
  StickyNote,
  UserRound,
} from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useChatMessageTrace } from "@/features/explainability/hooks";
import { AITrustPanel } from "@/features/explainability/components/AITrustPanel";
import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/types/chat";
import { BookmarkButton } from "@/features/workspace/components/BookmarkButton";
import { ChatMarkdown } from "./ChatMarkdown";
import { CitationCards } from "./CitationCards";

interface ChatMessageBubbleProps {
  message: ChatMessage;
  projectId: string;
  documentId?: string;
  projectName: string;
  isStreaming?: boolean;
  streamedContent?: string;
  isPinned?: boolean;
  canRegenerate?: boolean;
  onRegenerate?: () => void;
  onTogglePin?: () => void;
  onToggleNote?: () => void;
  showNoteEditor?: boolean;
  noteSlot?: React.ReactNode;
}

export function ChatMessageBubble({
  message,
  projectId,
  documentId,
  projectName,
  isStreaming,
  streamedContent,
  isPinned,
  canRegenerate,
  onRegenerate,
  onTogglePin,
  onToggleNote,
  showNoteEditor,
  noteSlot,
}: ChatMessageBubbleProps) {
  const isUser = message.role === "user";
  const [copied, setCopied] = useState(false);
  const content = isStreaming ? streamedContent ?? "" : message.content;
  const traceQuery = useChatMessageTrace(message.id, !isUser);
  const trace = traceQuery.data;
  const documentTitles =
    trace?.retrieval_chunks.reduce<Record<string, string>>((acc, chunk) => {
      if (chunk.document_id && message.citations.length) {
        const citation = message.citations.find((item) => item.document_id === chunk.document_id);
        if (citation) acc[chunk.document_id] = citation.document_title;
      }
      return acc;
    }, {}) ?? {};

  async function handleCopy() {
    await navigator.clipboard.writeText(message.content);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  }

  return (
    <div
      className={cn(
        "group flex gap-3 px-1 py-3 transition-all duration-300",
        isUser ? "flex-row-reverse" : "flex-row",
        isPinned && "rounded-[var(--radius-xl)] bg-accent/8 px-3 ring-1 ring-accent/20"
      )}
    >
      <div
        className={cn(
          "flex h-9 w-9 shrink-0 items-center justify-center rounded-full shadow-[var(--shadow-sm)]",
          isUser ? "bg-secondary text-secondary-foreground" : "bg-primary text-primary-foreground"
        )}
      >
        {isUser ? <UserRound className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>

      <div className={cn("min-w-0 max-w-[min(100%,46rem)]", isUser ? "items-end" : "items-start")}>
        <div
          className={cn(
            "rounded-[1.25rem] px-4 py-3 shadow-[var(--shadow-sm)] transition-all duration-200",
            isUser
              ? "rounded-tr-md bg-primary text-primary-foreground"
              : "rounded-tl-md border border-border/50 bg-white/85 backdrop-blur-md"
          )}
        >
          {!isUser && message.confidence && (
            <div className="mb-2">
              <ConfidencePill level={message.confidence as "high" | "medium" | "low"} />
            </div>
          )}

          {isUser ? (
            <p className="whitespace-pre-wrap text-sm leading-relaxed">{content}</p>
          ) : (
            <ChatMarkdown content={content} isStreaming={isStreaming} />
          )}
        </div>

        {!isUser && (
          <>
            <CitationCards
              citations={message.citations}
              projectId={projectId}
              retrievalChunks={trace?.retrieval_chunks}
              documentTitles={documentTitles}
            />

            <AITrustPanel trace={trace} projectId={projectId} documentTitles={documentTitles} />

            <div className="mt-2 flex flex-wrap items-center gap-1 opacity-100 transition-opacity md:opacity-0 md:group-hover:opacity-100">
              <ActionButton onClick={() => void handleCopy()} label={copied ? "Copied" : "Copy"} icon={copied ? Check : Copy} />
              {canRegenerate && onRegenerate && (
                <ActionButton onClick={onRegenerate} label="Regenerate" icon={RefreshCw} />
              )}
              {onTogglePin && (
                <ActionButton onClick={onTogglePin} label={isPinned ? "Unpin" : "Pin"} icon={Pin} active={isPinned} />
              )}
              <BookmarkButton
                projectId={projectId}
                documentId={documentId}
                targetType="chat_message"
                targetId={message.id}
                title={`AI response in ${projectName}`}
                summary={message.content.slice(0, 180)}
                snapshot={{ message }}
                label="Save"
              />
              {onToggleNote && (
                <ActionButton
                  onClick={onToggleNote}
                  label={showNoteEditor ? "Hide note" : "Note"}
                  icon={StickyNote}
                  active={showNoteEditor}
                />
              )}
            </div>

            {showNoteEditor && noteSlot && <div className="mt-3">{noteSlot}</div>}
          </>
        )}
      </div>
    </div>
  );
}

function ActionButton({
  onClick,
  label,
  icon: Icon,
  active,
}: {
  onClick: () => void;
  label: string;
  icon: typeof Copy;
  active?: boolean;
}) {
  return (
    <Button
      type="button"
      variant="ghost"
      size="sm"
      onClick={onClick}
      className={cn(
        "h-8 gap-1.5 rounded-full px-2.5 text-xs text-muted-foreground hover:text-foreground",
        active && "bg-accent/15 text-secondary"
      )}
    >
      <Icon className="h-3.5 w-3.5" />
      {label}
    </Button>
  );
}

function ConfidencePill({ level }: { level: "high" | "medium" | "low" }) {
  const styles = {
    high: "bg-success/15 text-success",
    medium: "bg-warning/15 text-warning",
    low: "bg-destructive/15 text-destructive",
  };

  return (
    <span className={cn("inline-flex items-center rounded-full px-2 py-0.5 text-[0.65rem] font-semibold uppercase tracking-wide", styles[level])}>
      {level} confidence
    </span>
  );
}
