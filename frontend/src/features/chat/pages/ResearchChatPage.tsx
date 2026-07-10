import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { Skeleton } from "@/design-system";
import { useDocument } from "@/features/documents/hooks";
import { useProjectChat, useDocumentChat, useChatHistory } from "@/features/chat/hooks";
import { useProject } from "@/features/projects/hooks";
import { NoteEditorCard } from "@/features/workspace/components/NoteEditorCard";
import { getErrorMessage } from "@/lib/api-client";
import type { ChatAction, ChatMessage } from "@/types/chat";
import { ChatComposer } from "../components/ChatComposer";
import { ChatMessageBubble } from "../components/ChatMessageBubble";
import { ChatTypingIndicator } from "../components/ChatTypingIndicator";
import { FollowUpSuggestions } from "../components/FollowUpSuggestions";
import { usePinnedMessages } from "../hooks/usePinnedMessages";
import { useSimulatedStream } from "../hooks/useSimulatedStream";
import { generateFollowUpQuestions } from "../utils/followUps";

export function ResearchChatPage() {
  const queryClient = useQueryClient();
  const { id: projectId = "", documentId: routeDocumentId } = useParams();
  const [searchParams] = useSearchParams();
  const documentId = routeDocumentId ?? searchParams.get("documentId") ?? undefined;
  const isDocumentScope = !!documentId;

  const { data: project, isLoading: projectLoading, error: projectError } = useProject(projectId);
  const { data: document } = useDocument(projectId, documentId ?? "");

  const [sessionId, setSessionId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [pendingAction, setPendingAction] = useState<ChatAction>("chat");
  const [lastUserMessage, setLastUserMessage] = useState<string | null>(null);
  const [noteMessageId, setNoteMessageId] = useState<string | null>(null);
  const [optimisticUserMessage, setOptimisticUserMessage] = useState<string | null>(null);
  const [streamingMessage, setStreamingMessage] = useState<ChatMessage | null>(null);
  const [followUps, setFollowUps] = useState<string[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const projectChat = useProjectChat(projectId);
  const documentChat = useDocumentChat(projectId, documentId ?? "");
  const chatMutation = isDocumentScope ? documentChat : projectChat;

  const { data: history, isLoading: historyLoading } = useChatHistory(sessionId);
  const { togglePin, isPinned } = usePinnedMessages(sessionId);

  const finishStreaming = useCallback(() => {
    setStreamingMessage((current) => {
      if (current) {
        void queryClient.invalidateQueries({ queryKey: ["chat-history"] });
      }
      return null;
    });
    setOptimisticUserMessage(null);
  }, [queryClient]);

  const streamedContent = useSimulatedStream(
    streamingMessage?.content ?? "",
    Boolean(streamingMessage),
    finishStreaming
  );

  const displayMessages = useMemo(() => {
    const base = history?.messages ?? [];
    const withOptimistic = optimisticUserMessage
      ? [
          ...base,
          {
            id: "optimistic-user",
            role: "user",
            content: optimisticUserMessage,
            action: pendingAction,
            confidence: null,
            low_confidence: false,
            citations: [],
            created_at: new Date().toISOString(),
          } satisfies ChatMessage,
        ]
      : base;

    if (!streamingMessage) return withOptimistic;

    return [
      ...withOptimistic,
      { ...streamingMessage, id: streamingMessage.id || "streaming-assistant" },
    ];
  }, [history?.messages, optimisticUserMessage, pendingAction, streamingMessage]);

  const pinnedMessages = displayMessages.filter(
    (message) => message.role === "assistant" && isPinned(message.id)
  );

  const regularMessages = displayMessages.filter(
    (message) => !(message.role === "assistant" && isPinned(message.id))
  );

  const lastAssistantId = [...displayMessages].reverse().find((m) => m.role === "assistant")?.id;

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [displayMessages, streamedContent, chatMutation.isPending]);

  async function sendMessage(message: string, action: ChatAction = "chat") {
    const trimmed = message.trim();
    if (!trimmed || chatMutation.isPending) return;

    setFollowUps([]);
    setLastUserMessage(trimmed);
    setOptimisticUserMessage(trimmed);
    setInput("");

    try {
      const result = await chatMutation.mutateAsync({
        message: trimmed,
        session_id: sessionId ?? undefined,
        action,
      });
      setSessionId(result.session_id);
      setStreamingMessage(result.message);
      setFollowUps(generateFollowUpQuestions(result.message.content, trimmed));
      setPendingAction("chat");
    } catch {
      setOptimisticUserMessage(null);
    }
  }

  async function handleRegenerate() {
    if (!lastUserMessage) return;
    await sendMessage(lastUserMessage, pendingAction);
  }

  function handleStop() {
    chatMutation.reset();
    setOptimisticUserMessage(null);
    setStreamingMessage(null);
    setFollowUps([]);
  }

  if (projectLoading) {
    return (
      <div className="space-y-4 py-4" aria-busy="true">
        <Skeleton className="h-6 w-32" />
        <Skeleton className="h-8 w-64" />
        <Skeleton className="min-h-[300px] flex-1 rounded-[var(--radius-xl)]" />
      </div>
    );
  }
  if (projectError || !project) {
    return <p className="text-destructive">{getErrorMessage(projectError)}</p>;
  }

  return (
    <div className="flex h-[calc(100dvh-7.5rem)] flex-col overflow-hidden">
      <header className="mb-3 shrink-0 space-y-1">
        <Link
          to={isDocumentScope ? `/projects/${projectId}/documents/${documentId}` : `/projects/${projectId}`}
          className="text-xs font-medium text-muted-foreground hover:text-foreground"
        >
          ← Back
        </Link>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Research Chat</h1>
        <p className="text-sm text-muted-foreground">
          {isDocumentScope ? document?.title ?? "Document" : project.name}
        </p>
      </header>

      <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-[var(--radius-xl)] border border-border/50 bg-white/35 shadow-[var(--shadow-sm)] backdrop-blur-sm">
        <div className="min-h-0 flex-1 overflow-y-auto px-3 py-4 md:px-5">
          {historyLoading && !history && (
            <div className="space-y-3" aria-busy="true" aria-label="Loading conversation">
              <Skeleton className="h-16 w-3/4 rounded-[var(--radius-lg)]" />
              <Skeleton className="ml-auto h-16 w-2/3 rounded-[var(--radius-lg)]" />
              <Skeleton className="h-20 w-4/5 rounded-[var(--radius-lg)]" />
            </div>
          )}

          {!sessionId && !historyLoading && !optimisticUserMessage && (
            <div className="flex h-full min-h-[280px] flex-col items-center justify-center px-6 text-center">
              <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-[var(--shadow-md)]">
                <span className="text-lg font-bold">IF</span>
              </div>
              <h2 className="text-lg font-semibold text-foreground">Ask your research corpus</h2>
              <p className="mt-2 max-w-md text-sm text-muted-foreground">
                Grounded answers with citations from your uploaded documents.
              </p>
            </div>
          )}

          {pinnedMessages.length > 0 && (
            <section className="mb-4 space-y-2 rounded-[var(--radius-xl)] border border-accent/20 bg-accent/5 p-3">
              <p className="px-1 text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
                Pinned
              </p>
              {pinnedMessages.map((message) => (
                <ChatMessageBubble
                  key={`pinned-${message.id}`}
                  message={message}
                  projectId={projectId}
                  documentId={documentId}
                  projectName={project.name}
                  isPinned
                  onTogglePin={() => togglePin(message.id)}
                />
              ))}
            </section>
          )}

          {regularMessages.map((message) => {
            const isStreaming = streamingMessage?.id === message.id || message.id === "streaming-assistant";
            return (
              <ChatMessageBubble
                key={message.id}
                message={message}
                projectId={projectId}
                documentId={documentId}
                projectName={project.name}
                isStreaming={isStreaming}
                streamedContent={isStreaming ? streamedContent : undefined}
                isPinned={isPinned(message.id)}
                canRegenerate={message.id === lastAssistantId && !isStreaming}
                onRegenerate={() => void handleRegenerate()}
                onTogglePin={() => togglePin(message.id)}
                onToggleNote={
                  message.role === "assistant"
                    ? () => setNoteMessageId(noteMessageId === message.id ? null : message.id)
                    : undefined
                }
                showNoteEditor={noteMessageId === message.id}
                noteSlot={
                  <NoteEditorCard
                    title="AI response note"
                    sourceType="ai_response"
                    projectId={projectId}
                    documentId={documentId}
                    chatMessageId={message.id}
                  />
                }
              />
            );
          })}

          {chatMutation.isPending && !streamingMessage && <ChatTypingIndicator />}

          {!chatMutation.isPending && followUps.length > 0 && (
            <FollowUpSuggestions
              suggestions={followUps}
              disabled={chatMutation.isPending}
              onSelect={(question) => void sendMessage(question)}
            />
          )}

          {chatMutation.error && (
            <p className="px-2 py-2 text-sm text-destructive">{getErrorMessage(chatMutation.error)}</p>
          )}

          <div ref={messagesEndRef} />
        </div>

        <ChatComposer
          value={input}
          onChange={setInput}
          onSubmit={() => void sendMessage(input, pendingAction)}
          onQuickAction={(action, message) => {
            setPendingAction(action);
            void sendMessage(message, action);
          }}
          disabled={chatMutation.isPending}
          isLoading={chatMutation.isPending}
          onStop={handleStop}
        />
      </div>
    </div>
  );
}
