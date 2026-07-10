import { Search } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { EmptyState, PageHeader, Skeleton } from "@/design-system";
import { useGlobalSearch } from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";

export function GlobalSearchPage() {
  const [searchParams] = useSearchParams();
  const initialQuery = searchParams.get("q") ?? "";
  const [query, setQuery] = useState(initialQuery);
  const [submitted, setSubmitted] = useState(initialQuery);

  useEffect(() => {
    const next = searchParams.get("q") ?? "";
    setQuery(next);
    setSubmitted(next);
  }, [searchParams]);
  const searchQuery = useGlobalSearch(submitted);

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setSubmitted(query.trim());
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title="Search"
        description="Search notes, tags, documents, and saved research."
      />

      <Card padding="sm">
        <CardContent className="p-0">
          <form onSubmit={handleSubmit} className="flex flex-col gap-2 sm:flex-row sm:gap-3">
            <Input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search notes, tags, documents..."
            />
            <Button type="submit" disabled={!query.trim()} className="shrink-0">
              Search
            </Button>
          </form>
        </CardContent>
      </Card>

      {submitted && (
        <Card padding="sm">
          <CardHeader className="p-0 pb-3">
            <CardTitle className="text-base">Results for &ldquo;{submitted}&rdquo;</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 p-0">
            {searchQuery.isLoading && (
              <div className="space-y-2" aria-busy="true">
                {Array.from({ length: 4 }).map((_, i) => (
                  <Skeleton key={i} className="h-14 rounded-[var(--radius-md)]" />
                ))}
              </div>
            )}
            {searchQuery.error && (
              <p className="text-sm text-destructive">{getErrorMessage(searchQuery.error)}</p>
            )}
            {!searchQuery.isLoading && !searchQuery.data?.results.length && (
              <EmptyState
                icon={Search}
                title="No matches found"
                description="Try broader keywords, a different phrase, or search for a document title."
                className="min-h-[180px]"
              />
            )}
            {searchQuery.data?.results.map((result) => (
              <div
                key={`${result.entity_type}-${result.entity_id}`}
                className="rounded-[var(--radius-md)] border border-border/50 bg-white/70 px-3 py-2.5 transition-all duration-200 hover:border-accent/20 hover:shadow-[var(--shadow-xs)]"
              >
                <p className="text-sm font-medium text-foreground">{result.title}</p>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  {result.entity_type.replaceAll("_", " ")}
                </p>
                {result.subtitle && (
                  <p className="mt-1 line-clamp-2 text-sm text-muted-foreground">{result.subtitle}</p>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
