import { Badge } from "@/design-system";
import type { DocumentTrustBadge } from "@/types/document";

const variantByTone: Record<string, "success" | "warning" | "accent" | "outline" | "destructive"> = {
  success: "success",
  warning: "warning",
  info: "accent",
  neutral: "outline",
  error: "destructive",
};

export function DocumentTrustBadges({
  badges,
  compact = false,
}: {
  badges: DocumentTrustBadge[];
  compact?: boolean;
}) {
  if (!badges.length) return null;

  const visibleBadges = compact ? badges.slice(0, 4) : badges;

  return (
    <div className="flex flex-wrap gap-2">
      {visibleBadges.map((badge) => (
        <Badge key={badge.id} variant={variantByTone[badge.tone] ?? "outline"} title={badge.detail ?? undefined}>
          {badge.label}
        </Badge>
      ))}
      {compact && badges.length > visibleBadges.length && (
        <Badge variant="outline">+{badges.length - visibleBadges.length} more</Badge>
      )}
    </div>
  );
}
