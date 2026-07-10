import { Bookmark, Check, ExternalLink, Eye } from "lucide-react";
import { useState } from "react";
import { toast } from "@/components/feedback";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useCreateBookmark } from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";
import { cn } from "@/lib/utils";
import type { DiscoveryResult } from "@/types/discovery";
import {
  formatAuthors,
  formatDocType,
  formatSource,
  trustVariant,
} from "../utils/formatDiscovery";

interface DiscoveryPaperCardProps {
  result: DiscoveryResult;
  selected: boolean;
  onToggleSelect: () => void;
  onPreview: () => void;
  projectId?: string;
}

export function DiscoveryPaperCard({
  result,
  selected,
  onToggleSelect,
  onPreview,
  projectId,
}: DiscoveryPaperCardProps) {
  const createBookmark = useCreateBookmark();
  const [bookmarked, setBookmarked] = useState(false);
  const authors = formatAuthors(result.authors);
  const trustPct = Math.round(result.trust_score * 100);

  async function handleBookmark() {
    try {
      await createBookmark.mutateAsync({
        project_id: projectId,
        target_type: "discovery_result",
        target_id: result.external_id,
        title: result.title,
        summary: result.abstract,
        url: result.url,
        snapshot: { result },
      });
      setBookmarked(true);
    } catch (error) {
      toast.error("Could not bookmark", getErrorMessage(error));
    }
  }

  return (
    <Card
      hoverable
      className={cn(
        "group relative overflow-hidden transition-all duration-200",
        selected && "ring-2 ring-primary ring-offset-2"
      )}
    >
      <div className="absolute left-0 top-0 h-full w-1 bg-gradient-to-b from-primary/80 to-accent/60 opacity-0 transition-opacity group-hover:opacity-100" />

      <div className="p-5">
        <div className="flex items-start gap-3">
          <label className="mt-1 flex cursor-pointer items-center">
            <input
              type="checkbox"
              checked={selected}
              onChange={onToggleSelect}
              className="h-4 w-4 rounded border-border text-primary focus:ring-primary"
              aria-label={`Select ${result.title}`}
            />
          </label>

          <div className="min-w-0 flex-1 space-y-3">
            <div className="space-y-2">
              <h3 className="font-display text-lg font-semibold leading-snug tracking-tight text-foreground">
                {result.title}
              </h3>

              <div className="flex flex-wrap gap-1.5">
                <Badge variant="outline" size="sm" className="capitalize">
                  {formatSource(result.source)}
                </Badge>
                <Badge variant="secondary" size="sm" className="capitalize">
                  {formatDocType(result.document_type)}
                </Badge>
                {result.publication_date && (
                  <Badge variant="outline" size="sm">
                    {result.publication_date}
                  </Badge>
                )}
                {result.citation_count != null && (
                  <Badge variant="outline" size="sm">
                    {result.citation_count.toLocaleString()} citations
                  </Badge>
                )}
                <Badge variant={trustVariant(result.trust_score)} size="sm">
                  Trust {trustPct}%
                </Badge>
                {authors && (
                  <Badge variant="accent" size="sm" className="max-w-full truncate">
                    {authors}
                  </Badge>
                )}
              </div>
            </div>

            {result.abstract && (
              <p className="line-clamp-2 text-sm leading-relaxed text-muted-foreground">
                {result.abstract}
              </p>
            )}

            {result.tags.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {result.tags.slice(0, 4).map((tag) => (
                  <span
                    key={tag}
                    className="rounded-full bg-muted/80 px-2.5 py-0.5 text-[0.7rem] font-medium text-muted-foreground"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            )}

            <div className="flex flex-wrap items-center gap-2 pt-1">
              <Button variant="outline" size="sm" className="rounded-full" onClick={onPreview}>
                <Eye className="mr-1.5 h-3.5 w-3.5" />
                Preview
              </Button>
              <Button
                variant="ghost"
                size="sm"
                className="rounded-full"
                onClick={() => void handleBookmark()}
                disabled={createBookmark.isPending || bookmarked}
              >
                {bookmarked ? (
                  <Check className="mr-1.5 h-3.5 w-3.5 text-success" />
                ) : (
                  <Bookmark className="mr-1.5 h-3.5 w-3.5" />
                )}
                {bookmarked ? "Saved" : "Bookmark"}
              </Button>
              <Button variant="ghost" size="sm" className="rounded-full" asChild>
                <a href={result.url} target="_blank" rel="noreferrer">
                  <ExternalLink className="mr-1.5 h-3.5 w-3.5" />
                  Source
                </a>
              </Button>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
}
