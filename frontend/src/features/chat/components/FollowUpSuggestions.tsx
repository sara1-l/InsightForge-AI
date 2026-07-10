import { Sparkles } from "lucide-react";

interface FollowUpSuggestionsProps {
  suggestions: string[];
  onSelect: (question: string) => void;
  disabled?: boolean;
}

export function FollowUpSuggestions({ suggestions, onSelect, disabled }: FollowUpSuggestionsProps) {
  if (!suggestions.length) return null;

  return (
    <div className="px-1 py-3">
      <div className="mb-2 flex items-center gap-2 text-xs font-medium text-muted-foreground">
        <Sparkles className="h-3.5 w-3.5 text-accent" />
        Suggested follow-ups
      </div>
      <div className="flex flex-wrap gap-2">
        {suggestions.map((question) => (
          <button
            key={question}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(question)}
            className="rounded-[1rem] border border-border/70 bg-white/65 px-3 py-2 text-left text-xs leading-snug text-foreground shadow-[var(--shadow-xs)] transition-all hover:-translate-y-0.5 hover:border-accent/40 hover:bg-white disabled:opacity-50"
          >
            {question}
          </button>
        ))}
      </div>
    </div>
  );
}
