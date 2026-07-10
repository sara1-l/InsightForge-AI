import { ArrowUp, Paperclip, Square } from "lucide-react";
import { useEffect, useRef, type FormEvent, type KeyboardEvent } from "react";
import { cn } from "@/lib/utils";
import { QUICK_ACTIONS, type ChatAction } from "@/types/chat";

interface ChatComposerProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  onQuickAction: (action: ChatAction, message: string) => void;
  disabled?: boolean;
  isLoading?: boolean;
  onStop?: () => void;
  placeholder?: string;
}

export function ChatComposer({
  value,
  onChange,
  onSubmit,
  onQuickAction,
  disabled,
  isLoading,
  onStop,
  placeholder = "Ask anything about your research documents...",
}: ChatComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 160)}px`;
  }, [value]);

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (!disabled && value.trim()) onSubmit();
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!disabled && value.trim()) onSubmit();
  }

  return (
    <div className="sticky bottom-0 z-10 border-t border-border/40 bg-gradient-to-t from-background via-background/95 to-transparent px-1 pb-1 pt-4">
      <div className="mb-3 flex gap-2 overflow-x-auto pb-1 [-ms-overflow-style:none] [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
        {QUICK_ACTIONS.slice(0, 6).map(({ action, label, message }) => (
          <button
            key={label}
            type="button"
            disabled={disabled}
            onClick={() => onQuickAction(action, message)}
            className="shrink-0 rounded-full border border-border/70 bg-white/70 px-3 py-1.5 text-xs font-medium text-foreground shadow-[var(--shadow-xs)] transition-all hover:-translate-y-0.5 hover:border-accent/40 hover:bg-white disabled:opacity-50"
          >
            {label}
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit} className="relative">
        <div
          className={cn(
            "flex items-end gap-2 rounded-[1.5rem] border border-white/60 bg-white/80 p-2 shadow-[var(--shadow-md)] backdrop-blur-xl transition-all duration-200",
            "focus-within:border-accent/50 focus-within:shadow-[var(--shadow-lg)]"
          )}
        >
          <button
            type="button"
            disabled
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-muted-foreground opacity-40"
            aria-label="Attach"
          >
            <Paperclip className="h-4 w-4" />
          </button>

          <textarea
            ref={textareaRef}
            value={value}
            onChange={(event) => onChange(event.target.value)}
            onKeyDown={handleKeyDown}
            rows={1}
            disabled={disabled}
            placeholder={placeholder}
            className="max-h-40 min-h-[2.75rem] flex-1 resize-none bg-transparent px-1 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none"
          />

          {isLoading ? (
            <button
              type="button"
              onClick={onStop}
              className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-muted text-foreground transition-colors hover:bg-muted/80"
              aria-label="Stop"
            >
              <Square className="h-4 w-4" />
            </button>
          ) : (
            <button
              type="submit"
              disabled={disabled || !value.trim()}
              className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-[var(--shadow-sm)] transition-all hover:scale-105 disabled:scale-100 disabled:opacity-40"
              aria-label="Send message"
            >
              <ArrowUp className="h-4 w-4" />
            </button>
          )}
        </div>
        <p className="mt-2 text-center text-[0.65rem] text-muted-foreground">
          Enter to send · Shift+Enter for newline · Grounded in your uploaded documents
        </p>
      </form>
    </div>
  );
}
