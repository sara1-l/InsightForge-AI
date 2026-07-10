import { Loader2, Search, Sparkles } from "lucide-react";
import type { FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { DiscoveryProviderInfo } from "@/types/discovery";

interface DiscoverySearchHeroProps {
  topic: string;
  onTopicChange: (value: string) => void;
  onSubmit: (event: FormEvent) => void;
  isSearching: boolean;
  providers?: DiscoveryProviderInfo[];
  providersLoading?: boolean;
  compact?: boolean;
}

export function DiscoverySearchHero({
  topic,
  onTopicChange,
  onSubmit,
  isSearching,
  providers = [],
  providersLoading,
  compact,
}: DiscoverySearchHeroProps) {
  return (
    <section
      className={cn(
        "relative overflow-hidden rounded-[var(--radius-xl)] border border-border/50",
        compact
          ? "bg-white/60 px-4 py-5 shadow-[var(--shadow-sm)] backdrop-blur-md"
          : "bg-gradient-to-br from-primary/8 via-white/70 to-accent/10 px-6 py-12 shadow-[var(--shadow-md)] backdrop-blur-md md:px-10 md:py-14"
      )}
    >
      {!compact && (
        <div
          aria-hidden
          className="pointer-events-none absolute -right-16 -top-16 h-56 w-56 rounded-full bg-accent/15 blur-3xl"
        />
      )}

      <div className="relative mx-auto max-w-3xl text-center">
        {!compact && (
          <>
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-accent/25 bg-white/70 px-3 py-1 text-xs font-medium text-secondary shadow-[var(--shadow-xs)]">
              <Sparkles className="h-3.5 w-3.5" />
              Academic discovery across trusted sources
            </div>
            <h1 className="font-display text-3xl font-semibold tracking-tight text-foreground md:text-4xl">
              Discover research that matters
            </h1>
            <p className="mx-auto mt-3 max-w-xl text-sm leading-relaxed text-muted-foreground md:text-base">
              Search papers, reports, and datasets — then import them straight into your projects.
            </p>
          </>
        )}

        <form
          onSubmit={onSubmit}
          className={cn("relative", compact ? "mt-0" : "mt-8")}
        >
          <div
            className={cn(
              "flex items-center gap-2 rounded-[1.75rem] border border-white/70 bg-white/85 p-2 shadow-[var(--shadow-lg)] backdrop-blur-xl transition-all",
              "focus-within:border-accent/40 focus-within:shadow-[var(--shadow-xl)]"
            )}
          >
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
              <Search className="h-5 w-5" />
            </div>
            <input
              value={topic}
              onChange={(event) => onTopicChange(event.target.value)}
              placeholder="Search topics, authors, or keywords..."
              className="min-w-0 flex-1 bg-transparent px-1 py-3 text-base text-foreground placeholder:text-muted-foreground focus:outline-none"
            />
            <Button
              type="submit"
              disabled={isSearching || !topic.trim()}
              className="h-11 shrink-0 rounded-full px-6"
            >
              {isSearching ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Searching
                </>
              ) : (
                "Discover"
              )}
            </Button>
          </div>
        </form>

        <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
          {providersLoading && (
            <span className="text-xs text-muted-foreground">Loading sources…</span>
          )}
          {providers.map((provider) => (
            <Badge key={provider.id} variant="outline" size="sm">
              {provider.name}
            </Badge>
          ))}
        </div>
      </div>
    </section>
  );
}
