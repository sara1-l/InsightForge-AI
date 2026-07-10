import { ArrowRight, Search } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import { Icon } from "@/design-system";
import { useGlobalSearch } from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";
import { cn } from "@/lib/utils";

interface GlobalSearchCommandProps {
  open: boolean;
  onClose: () => void;
}

export function GlobalSearchCommand({ open, onClose }: GlobalSearchCommandProps) {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const trimmed = query.trim();
  const searchQuery = useGlobalSearch(trimmed);

  useEffect(() => {
    if (!open) return;

    setQuery("");
    const frame = requestAnimationFrame(() => inputRef.current?.focus());

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }

    document.addEventListener("keydown", handleKeyDown);
    document.body.style.overflow = "hidden";

    return () => {
      cancelAnimationFrame(frame);
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = "";
    };
  }, [open, onClose]);

  function goToFullSearch() {
    if (!trimmed) return;
    onClose();
    navigate(`/workspace/search?q=${encodeURIComponent(trimmed)}`);
  }

  function handleKeyDown(event: React.KeyboardEvent) {
    if (event.key === "Enter") {
      event.preventDefault();
      goToFullSearch();
    }
  }

  if (!open) return null;

  return createPortal(
    <div className="fixed inset-0 z-[60] flex items-start justify-center px-4 pt-[12vh]">
      <button
        type="button"
        aria-label="Close search"
        className="absolute inset-0 bg-primary/35 backdrop-blur-sm transition-opacity duration-300"
        onClick={onClose}
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Global search"
        className={cn(
          "relative z-10 w-full max-w-2xl overflow-hidden rounded-[var(--radius-xl)]",
          "border border-white/50 bg-white/80 shadow-[var(--shadow-xl)] backdrop-blur-xl",
          "ds-fade-in"
        )}
      >
        <div className="border-b border-border/50 px-4 py-3">
          <div className="relative">
            <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-1 text-muted-foreground">
              <Icon icon={Search} size="sm" />
            </div>
            <input
              ref={inputRef}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Search projects, documents, notes, tags..."
              className="h-11 w-full rounded-full border border-white/60 bg-white/70 pl-9 pr-16 text-sm text-foreground shadow-[var(--shadow-xs)] backdrop-blur-md transition-all duration-200 placeholder:text-muted-foreground focus:border-accent focus:outline-none focus:ring-4 focus:ring-[var(--color-ring)]"
            />
            <kbd className="pointer-events-none absolute inset-y-0 right-3 my-auto hidden h-6 items-center rounded-full border border-border/70 bg-white/70 px-2 text-[0.65rem] font-medium text-muted-foreground sm:flex">
              ESC
            </kbd>
          </div>
        </div>

        <div className="max-h-[min(24rem,50vh)] overflow-y-auto px-2 py-2">
          {!trimmed && (
            <p className="px-3 py-6 text-center text-sm text-muted-foreground">
              Global search across your workspace. Press Enter for full results.
            </p>
          )}

          {trimmed && searchQuery.isLoading && (
            <p className="px-3 py-4 text-sm text-muted-foreground">Searching...</p>
          )}

          {trimmed && searchQuery.error && (
            <p className="px-3 py-4 text-sm text-destructive">{getErrorMessage(searchQuery.error)}</p>
          )}

          {trimmed && !searchQuery.isLoading && !searchQuery.data?.results.length && (
            <p className="px-3 py-4 text-sm text-muted-foreground">No matches found.</p>
          )}

          {searchQuery.data?.results.slice(0, 8).map((result) => (
            <button
              key={`${result.entity_type}-${result.entity_id}`}
              type="button"
              onClick={goToFullSearch}
              className="flex w-full items-start gap-3 rounded-[var(--radius-md)] px-3 py-2.5 text-left transition-colors duration-200 hover:bg-muted"
            >
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-foreground">{result.title}</p>
                <p className="mt-0.5 text-xs uppercase tracking-wide text-muted-foreground">
                  {result.entity_type.replaceAll("_", " ")}
                </p>
              </div>
              <ArrowRight className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" />
            </button>
          ))}

          {trimmed && (
            <button
              type="button"
              onClick={goToFullSearch}
              className="mt-1 flex w-full items-center justify-center gap-2 rounded-[var(--radius-md)] px-3 py-2.5 text-sm font-medium text-secondary transition-colors duration-200 hover:bg-muted"
            >
              View all results
              <ArrowRight className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>
    </div>,
    document.body
  );
}

export function useGlobalSearchShortcut(onOpen: () => void) {
  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        onOpen();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onOpen]);
}
