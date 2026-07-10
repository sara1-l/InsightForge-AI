import { Badge } from "@/design-system";
import type { AIResponseTrace } from "@/types/explainability";
import { formatDuration, formatModelLabel, formatUsd } from "../trustUtils";

export function AnswerFooter({ trace }: { trace: AIResponseTrace | null | undefined }) {
  if (!trace) return null;

  return (
    <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
      <Badge variant="outline">Generated using {formatModelLabel(trace)}</Badge>
      <Badge variant="outline">Response time {formatDuration(trace.total_ms)}</Badge>
      <Badge variant="outline">
        Tokens {trace.total_tokens ?? "—"}
      </Badge>
      <Badge variant="outline">Estimated cost {formatUsd(trace.estimated_cost_usd)}</Badge>
      <Badge variant="outline">Trace {trace.id.slice(0, 8)}</Badge>
    </div>
  );
}
