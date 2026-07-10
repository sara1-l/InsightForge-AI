import { Bot, Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

export function ChatTypingIndicator() {
  return (
    <div className="flex items-start gap-3 px-1 py-2">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-[var(--shadow-sm)]">
        <Bot className="h-4 w-4" />
      </div>
      <div className="rounded-[1.25rem] rounded-tl-md border border-border/50 bg-white/80 px-4 py-3 shadow-[var(--shadow-sm)] backdrop-blur-md">
        <div className="mb-2 flex items-center gap-2 text-xs font-medium text-muted-foreground">
          <Sparkles className="h-3.5 w-3.5 text-accent" />
          Researching your documents
        </div>
        <div className="flex items-center gap-1.5">
          {[0, 1, 2].map((index) => (
            <span
              key={index}
              className="h-2 w-2 rounded-full bg-accent/80 animate-bounce"
              style={{ animationDelay: `${index * 140}ms` }}
            />
          ))}
        </div>
      </div>
    </div>
  );
}

export function ChatThinkingLabel({ className }: { className?: string }) {
  return (
    <span className={cn("text-xs font-medium text-muted-foreground", className)}>
      InsightForge is thinking...
    </span>
  );
}
