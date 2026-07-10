import { ArrowDownUp, Filter } from "lucide-react";
import { cn } from "@/lib/utils";
import type { DiscoveryDocumentType, DiscoverySortBy } from "@/types/discovery";

const DOCUMENT_TYPE_OPTIONS: { value: DiscoveryDocumentType; label: string }[] = [
  { value: "research_paper", label: "Papers" },
  { value: "news", label: "News" },
  { value: "technical_documentation", label: "Docs" },
  { value: "government_report", label: "Reports" },
  { value: "dataset", label: "Datasets" },
];

const SORT_OPTIONS: { value: DiscoverySortBy; label: string }[] = [
  { value: "relevance", label: "Relevance" },
  { value: "date", label: "Newest" },
  { value: "citations", label: "Most cited" },
];

interface DiscoveryFilterChipsProps {
  selectedTypes: DiscoveryDocumentType[];
  onToggleType: (type: DiscoveryDocumentType) => void;
  onClearTypes: () => void;
  sortBy: DiscoverySortBy;
  onSortChange: (sort: DiscoverySortBy) => void;
  resultCount?: number;
}

export function DiscoveryFilterChips({
  selectedTypes,
  onToggleType,
  onClearTypes,
  sortBy,
  onSortChange,
  resultCount,
}: DiscoveryFilterChipsProps) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
          <Filter className="h-3.5 w-3.5" />
          Type
        </span>
        {DOCUMENT_TYPE_OPTIONS.map((option) => {
          const active = selectedTypes.includes(option.value);
          return (
            <button
              key={option.value}
              type="button"
              onClick={() => onToggleType(option.value)}
              className={cn(
                "rounded-full border px-3 py-1.5 text-xs font-medium transition-all",
                active
                  ? "border-primary bg-primary text-primary-foreground shadow-[var(--shadow-xs)]"
                  : "border-border/70 bg-white/70 text-foreground hover:border-accent/40 hover:bg-white"
              )}
            >
              {option.label}
            </button>
          );
        })}
        {selectedTypes.length > 0 && (
          <button
            type="button"
            onClick={onClearTypes}
            className="text-xs font-medium text-muted-foreground hover:text-foreground"
          >
            Clear
          </button>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
            <ArrowDownUp className="h-3.5 w-3.5" />
            Sort
          </span>
          {SORT_OPTIONS.map((option) => (
            <button
              key={option.value}
              type="button"
              onClick={() => onSortChange(option.value)}
              className={cn(
                "rounded-full border px-3 py-1.5 text-xs font-medium transition-all",
                sortBy === option.value
                  ? "border-secondary bg-secondary/10 text-secondary"
                  : "border-border/70 bg-white/60 text-muted-foreground hover:text-foreground"
              )}
            >
              {option.label}
            </button>
          ))}
        </div>
        {resultCount != null && (
          <p className="text-sm text-muted-foreground">
            <span className="font-semibold text-foreground">{resultCount}</span> results
          </p>
        )}
      </div>
    </div>
  );
}

export { DOCUMENT_TYPE_OPTIONS, SORT_OPTIONS };
