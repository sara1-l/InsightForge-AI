import { Badge, StatusChip } from "@/design-system";
import { cn } from "@/lib/utils";
import { getConfidenceLevel } from "../trustUtils";

interface ConfidenceMeterProps {
  score: number | null;
  compact?: boolean;
}

export function ConfidenceMeter({ score, compact = false }: ConfidenceMeterProps) {
  const level = getConfidenceLevel(score);

  return (
    <div className={cn("space-y-2", compact && "space-y-1")}>
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-foreground">Confidence</span>
          <StatusChip status={level.tone}>{level.label}</StatusChip>
        </div>
        <Badge variant={level.tone === "success" ? "success" : level.tone === "warning" ? "warning" : level.tone === "pending" ? "accent" : "destructive"}>
          {level.percent != null ? `${level.percent}%` : "Unknown"}
        </Badge>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-muted">
        <div
          className={cn(
            "h-full rounded-full transition-all duration-300",
            level.tone === "success" && "bg-success",
            level.tone === "warning" && "bg-warning",
            level.tone === "pending" && "bg-accent",
            level.tone === "error" && "bg-destructive"
          )}
          style={{ width: `${level.percent ?? 0}%` }}
        />
      </div>
    </div>
  );
}
