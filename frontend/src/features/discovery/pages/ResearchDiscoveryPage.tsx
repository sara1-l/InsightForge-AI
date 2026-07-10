import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { Download, FileSearch, History, Loader2, Sparkles, Star } from "lucide-react";
import { toast } from "@/components/feedback";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { DiscoveryFilterChips } from "@/features/discovery/components/DiscoveryFilterChips";
import { DiscoveryImportOverlay } from "@/features/discovery/components/DiscoveryImportOverlay";
import { DiscoveryOverviewPanel } from "@/features/discovery/components/DiscoveryOverviewPanel";
import { DiscoveryPaperCard } from "@/features/discovery/components/DiscoveryPaperCard";
import { DiscoveryPreviewModal } from "@/features/discovery/components/DiscoveryPreviewModal";
import { DiscoverySearchHero } from "@/features/discovery/components/DiscoverySearchHero";
import {
  useDiscoveryHistory,
  useDiscoveryImport,
  useDiscoveryProviders,
  useDiscoverySearch,
  useToggleDiscoveryFavorite,
} from "@/features/discovery/hooks";
import { useInfiniteResults } from "@/features/discovery/hooks/useInfiniteResults";
import { useProjectItems } from "@/features/projects/hooks";
import { useCreateFavorite } from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";
import type {
  DiscoveryDocumentType,
  DiscoveryResult,
  DiscoverySearchResponse,
  DiscoverySortBy,
} from "@/types/discovery";

export function ResearchDiscoveryPage() {
  const { id: projectIdFromRoute = "" } = useParams();
  const {
    items: projectItems,
    isLoading: projectsLoading,
    error: projectsError,
    isError: projectsIsError,
  } = useProjectItems();
  const { data: providers, isLoading: providersLoading, error: providersError } =
    useDiscoveryProviders();
  const { data: history, error: historyError } = useDiscoveryHistory();
  const search = useDiscoverySearch();
  const importMutation = useDiscoveryImport();
  const toggleFavorite = useToggleDiscoveryFavorite();
  const createFavorite = useCreateFavorite();

  const [topic, setTopic] = useState("");
  const [activeTab, setActiveTab] = useState<"results" | "assistant" | "history">("results");
  const [selectedTypes, setSelectedTypes] = useState<DiscoveryDocumentType[]>([]);
  const [sortBy, setSortBy] = useState<DiscoverySortBy>("relevance");
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [searchResult, setSearchResult] = useState<DiscoverySearchResponse | null>(null);
  const [previewItem, setPreviewItem] = useState<DiscoveryResult | null>(null);
  const [projectId, setProjectId] = useState(projectIdFromRoute);
  const [importSuccess, setImportSuccess] = useState(false);
  const [lastImportCount, setLastImportCount] = useState(0);

  useEffect(() => {
    if (projectIdFromRoute) setProjectId(projectIdFromRoute);
  }, [projectIdFromRoute]);

  const providerList = Array.isArray(providers) ? providers : [];
  const recentSearches = Array.isArray(history?.recent) ? history.recent : [];
  const importedResources = Array.isArray(history?.imported) ? history.imported : [];

  const filteredResults = useMemo(() => {
    if (!searchResult) return [];
    let results = [...searchResult.results];
    if (selectedTypes.length > 0) {
      results = results.filter((result) => selectedTypes.includes(result.document_type));
    }
    if (sortBy === "date") {
      results.sort((a, b) => (b.publication_date ?? "").localeCompare(a.publication_date ?? ""));
    } else if (sortBy === "citations") {
      results.sort((a, b) => (b.citation_count ?? 0) - (a.citation_count ?? 0));
    }
    return results;
  }, [searchResult, selectedTypes, sortBy]);

  const { visibleItems, hasMore, sentinelRef, loaded, total } =
    useInfiniteResults(filteredResults);

  async function handleSearch(event: FormEvent) {
    event.preventDefault();
    const trimmed = topic.trim();
    if (!trimmed) return;
    try {
      const data = await search.mutateAsync({
        topic: trimmed,
        document_types: selectedTypes.length > 0 ? selectedTypes : undefined,
        sort_by: sortBy,
      });
      setSearchResult(data);
      setSelectedIds(new Set());
      setActiveTab("results");
    } catch {
      // surfaced below
    }
  }

  function toggleSelection(externalId: string) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(externalId)) next.delete(externalId);
      else next.add(externalId);
      return next;
    });
  }

  function toggleType(type: DiscoveryDocumentType) {
    setSelectedTypes((prev) =>
      prev.includes(type) ? prev.filter((item) => item !== type) : [...prev, type]
    );
  }

  async function handleImport() {
    if (!searchResult || selectedIds.size === 0) return;
    const targetProject = projectId || projectItems[0]?.id;
    if (!targetProject) {
      toast.warning("Create a project first", "You need a project before importing resources.");
      return;
    }
    setImportSuccess(false);
    const importCount = selectedIds.size;
    try {
      await importMutation.mutateAsync({
        project_id: targetProject,
        search_id: searchResult.search_id,
        items: Array.from(selectedIds).map((external_id) => ({ external_id })),
      });
      setLastImportCount(importCount);
      setSelectedIds(new Set());
      setImportSuccess(true);
      toast.success("Import complete", `${importCount} resource${importCount === 1 ? "" : "s"} imported.`);
      window.setTimeout(() => setImportSuccess(false), 2200);
    } catch (err) {
      toast.error("Import failed", getErrorMessage(err));
    }
  }

  async function handleToggleFavorite() {
    if (!searchResult) return;
    try {
      await toggleFavorite.mutateAsync({
        searchId: searchResult.search_id,
        isFavorite: true,
      });
      await createFavorite.mutateAsync({
        target_type: "discovery_result",
        target_id: searchResult.search_id,
        title: searchResult.topic,
      });
      toast.success("Added to favorites");
    } catch (err) {
      toast.error("Could not favorite", getErrorMessage(err));
    }
  }

  const targetProjectId = projectId || projectItems[0]?.id;

  return (
    <div className="space-y-6">
      {projectIdFromRoute ? (
        <Link
          to={`/projects/${projectIdFromRoute}`}
          className="text-xs font-medium uppercase tracking-[0.14em] text-muted-foreground hover:text-foreground"
        >
          ← Back to project
        </Link>
      ) : (
        <Link
          to="/"
          className="text-xs font-medium uppercase tracking-[0.14em] text-muted-foreground hover:text-foreground"
        >
          ← Back to projects
        </Link>
      )}

      <DiscoverySearchHero
        topic={topic}
        onTopicChange={setTopic}
        onSubmit={(event) => void handleSearch(event)}
        isSearching={search.isPending}
        providers={providerList}
        providersLoading={providersLoading}
        compact={Boolean(searchResult)}
      />

      {providersError && (
        <p className="text-center text-sm text-destructive">
          Could not load discovery sources: {getErrorMessage(providersError)}
        </p>
      )}

      {search.error && (
        <p className="text-center text-sm text-destructive">{getErrorMessage(search.error)}</p>
      )}

      {projectsIsError && (
        <Card hoverable className="border-destructive/40">
          <CardHeader>
            <CardTitle className="text-base">Could not load projects</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-destructive">{getErrorMessage(projectsError)}</p>
          </CardContent>
        </Card>
      )}

      {searchResult && (
        <>
          <DiscoveryFilterChips
            selectedTypes={selectedTypes}
            onToggleType={toggleType}
            onClearTypes={() => setSelectedTypes([])}
            sortBy={sortBy}
            onSortChange={setSortBy}
            resultCount={filteredResults.length}
          />

          <div className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-xl)] border border-border/50 bg-white/50 px-4 py-3 shadow-[var(--shadow-xs)]">
            <div className="flex flex-wrap gap-2">
              {(["results", "assistant", "history"] as const).map((tab) => (
                <Button
                  key={tab}
                  variant={activeTab === tab ? "default" : "outline"}
                  size="sm"
                  className="rounded-full"
                  onClick={() => setActiveTab(tab)}
                >
                  {tab === "results" && `Results (${filteredResults.length})`}
                  {tab === "assistant" && (
                    <>
                      <Sparkles className="mr-1.5 h-3.5 w-3.5" />
                      AI Assistant
                    </>
                  )}
                  {tab === "history" && (
                    <>
                      <History className="mr-1.5 h-3.5 w-3.5" />
                      History
                    </>
                  )}
                </Button>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <select
                value={projectId}
                onChange={(event) => setProjectId(event.target.value)}
                disabled={projectsLoading || projectsIsError}
                className="rounded-full border border-border bg-white/80 px-3 py-1.5 text-sm disabled:opacity-50"
              >
                <option value="">
                  {projectsLoading
                    ? "Loading projects…"
                    : projectItems.length === 0
                      ? "No projects"
                      : "Import to project"}
                </option>
                {projectItems.map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.name}
                  </option>
                ))}
              </select>
              <Button
                size="sm"
                className="rounded-full"
                disabled={
                  selectedIds.size === 0 ||
                  importMutation.isPending ||
                  projectsLoading ||
                  projectItems.length === 0
                }
                onClick={() => void handleImport()}
              >
                <Download className="mr-1.5 h-3.5 w-3.5" />
                Import ({selectedIds.size})
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="rounded-full"
                onClick={() => void handleToggleFavorite()}
              >
                <Star className="mr-1.5 h-3.5 w-3.5" />
                Save search
              </Button>
            </div>
          </div>

          {activeTab === "results" && (
            <div className="space-y-4">
              {filteredResults.length === 0 ? (
                <EmptyState
                  icon={FileSearch}
                  title="No results match your filters"
                  description="Try clearing filters or broadening your search topic."
                />
              ) : (
                <>
                  {visibleItems.map((result) => (
                    <DiscoveryPaperCard
                      key={result.external_id}
                      result={result}
                      selected={selectedIds.has(result.external_id)}
                      onToggleSelect={() => toggleSelection(result.external_id)}
                      onPreview={() => setPreviewItem(result)}
                      projectId={targetProjectId}
                    />
                  ))}

                  {hasMore && (
                    <div
                      ref={sentinelRef}
                      className="flex items-center justify-center py-6 text-sm text-muted-foreground"
                    >
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Loading more papers… ({loaded} of {total})
                    </div>
                  )}
                </>
              )}
            </div>
          )}

          {activeTab === "assistant" && <DiscoveryOverviewPanel data={searchResult} />}

          {activeTab === "history" && (
            <div className="grid gap-4 lg:grid-cols-2">
              {historyError && (
                <p className="text-sm text-destructive lg:col-span-2">
                  Could not load search history: {getErrorMessage(historyError)}
                </p>
              )}
              <Card hoverable>
                <CardHeader>
                  <CardTitle className="text-base tracking-tight">Recent searches</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {recentSearches.length === 0 && (
                    <p className="text-sm text-muted-foreground">No searches yet.</p>
                  )}
                  {recentSearches.map((item) => (
                    <div
                      key={item.id}
                      className="flex items-center justify-between gap-3 rounded-[var(--radius-md)] border border-border/50 bg-muted/20 px-3 py-2"
                    >
                      <span className="text-sm font-medium">{item.topic}</span>
                      <span className="shrink-0 text-xs text-muted-foreground">
                        {item.total_results} results
                      </span>
                    </div>
                  ))}
                </CardContent>
              </Card>
              <Card hoverable>
                <CardHeader>
                  <CardTitle className="text-base tracking-tight">Imported resources</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {importedResources.length === 0 && (
                    <p className="text-sm text-muted-foreground">No imports yet.</p>
                  )}
                  {importedResources.map((item) => (
                    <div
                      key={item.id}
                      className="flex items-center justify-between gap-3 rounded-[var(--radius-md)] border border-border/50 bg-muted/20 px-3 py-2"
                    >
                      <span className="line-clamp-1 text-sm font-medium">{item.title}</span>
                      <span className="shrink-0 rounded-full bg-muted px-2 py-0.5 text-xs capitalize text-muted-foreground">
                        {item.status}
                      </span>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>
          )}
        </>
      )}

      <DiscoveryPreviewModal
        result={previewItem}
        onClose={() => setPreviewItem(null)}
        projectId={targetProjectId}
      />

      <DiscoveryImportOverlay
        active={importMutation.isPending}
        success={importSuccess}
        count={importMutation.isPending ? selectedIds.size : lastImportCount}
      />
    </div>
  );
}
