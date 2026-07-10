import { Bookmark, Star } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, PageHeader, Skeleton } from "@/design-system";
import { useBookmarks, useFavorites } from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";

export function BookmarksPage() {
  const bookmarksQuery = useBookmarks();
  const favoritesQuery = useFavorites();

  return (
    <div className="space-y-5">
      <PageHeader
        title="Bookmarks"
        description="Saved highlights, documents, and favorites."
      />

      <div className="grid gap-3 lg:grid-cols-2">
        <Card hoverable padding="sm">
          <CardHeader className="p-0 pb-3">
            <CardTitle className="text-base">Saved Bookmarks</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 p-0">
            {bookmarksQuery.isLoading && (
              <div className="space-y-2" aria-busy="true">
                {Array.from({ length: 3 }).map((_, i) => (
                  <Skeleton key={i} className="h-16 rounded-[var(--radius-md)]" />
                ))}
              </div>
            )}
            {bookmarksQuery.error && (
              <p className="text-sm text-[var(--color-destructive)]">
                {getErrorMessage(bookmarksQuery.error)}
              </p>
            )}
            {!bookmarksQuery.isLoading && !bookmarksQuery.data?.length && (
              <EmptyState
                icon={Bookmark}
                title="No bookmarks yet"
                description="Save useful documents, AI responses, and research findings to revisit them here."
                className="min-h-[180px]"
              />
            )}
            {bookmarksQuery.data?.map((bookmark) => (
              <div key={bookmark.id} className="rounded-[var(--radius-md)] border border-border/50 bg-white/60 px-3 py-2.5">
                <p className="text-sm font-medium text-foreground">{bookmark.title}</p>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  {bookmark.target_type.replaceAll("_", " ")}
                </p>
                {bookmark.summary && <p className="mt-1.5 line-clamp-2 text-sm text-muted-foreground">{bookmark.summary}</p>}
                {bookmark.url && (
                  <a
                    href={bookmark.url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-block text-sm font-medium text-[var(--color-primary)] hover:underline"
                  >
                    Open source
                  </a>
                )}
              </div>
            ))}
          </CardContent>
        </Card>

        <Card hoverable padding="sm">
          <CardHeader className="p-0 pb-3">
            <CardTitle className="text-base">Favorites</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 p-0">
            {favoritesQuery.isLoading && (
              <div className="space-y-2" aria-busy="true">
                {Array.from({ length: 3 }).map((_, i) => (
                  <Skeleton key={i} className="h-12 rounded-[var(--radius-md)]" />
                ))}
              </div>
            )}
            {favoritesQuery.error && (
              <p className="text-sm text-[var(--color-destructive)]">
                {getErrorMessage(favoritesQuery.error)}
              </p>
            )}
            {!favoritesQuery.isLoading && !favoritesQuery.data?.length && (
              <EmptyState
                icon={Star}
                title="No favorites yet"
                description="Favorite important projects or discovery items to keep them within easy reach."
                className="min-h-[180px]"
              />
            )}
            {favoritesQuery.data?.map((favorite) => (
              <div key={favorite.id} className="rounded-[var(--radius-md)] border border-border/50 bg-white/60 px-3 py-2.5">
                <p className="text-sm font-medium text-foreground">{favorite.title}</p>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  {favorite.target_type.replaceAll("_", " ")}
                </p>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
