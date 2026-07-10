import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import type { DiscoverySearchResponse } from "@/types/discovery";

export function DiscoveryOverviewPanel({ data }: { data: DiscoverySearchResponse }) {
  const overview = data.overview;
  const related = data.related_topics;
  if (!overview && !related) return null;

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {overview && (
        <Card hoverable>
          <CardHeader>
            <CardTitle className="font-display text-lg tracking-tight">AI Research Assistant</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-sm leading-relaxed">
            <p className="text-foreground">{overview.topic_overview}</p>
            {overview.popular_research_areas.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                  Popular areas
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {overview.popular_research_areas.map((item) => (
                    <Badge key={item} variant="accent" size="sm">
                      {item}
                    </Badge>
                  ))}
                </div>
              </div>
            )}
            {overview.important_technologies.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                  Technologies
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {overview.important_technologies.map((item) => (
                    <Badge key={item} variant="outline" size="sm">
                      {item}
                    </Badge>
                  ))}
                </div>
              </div>
            )}
            {overview.suggested_reading_order.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                  Reading order
                </p>
                <ol className="space-y-1.5">
                  {overview.suggested_reading_order.map((item, index) => (
                    <li key={item} className="flex items-start gap-2 text-muted-foreground">
                      <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-muted text-[0.65rem] font-semibold text-foreground">
                        {index + 1}
                      </span>
                      {item}
                    </li>
                  ))}
                </ol>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {related && (
        <Card hoverable>
          <CardHeader>
            <CardTitle className="font-display text-lg tracking-tight">Related Topics</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            {related.topic_chain.length > 0 && (
              <div className="flex flex-wrap items-center gap-2">
                {related.topic_chain.map((item, index) => (
                  <div key={`${item.topic}-${index}`} className="flex items-center gap-2">
                    {index > 0 && <span className="text-muted-foreground">→</span>}
                    <Badge variant="secondary" size="sm">
                      {item.topic}
                      {item.level ? ` · ${item.level}` : ""}
                    </Badge>
                  </div>
                ))}
              </div>
            )}
            {related.prerequisites.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                  Prerequisites
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {related.prerequisites.map((item) => (
                    <Badge key={item} variant="outline" size="sm">
                      {item}
                    </Badge>
                  ))}
                </div>
              </div>
            )}
            {related.advanced.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                  Advanced
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {related.advanced.map((item) => (
                    <Badge key={item} variant="accent" size="sm">
                      {item}
                    </Badge>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
