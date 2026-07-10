import { Badge } from "@/design-system";
import type { AIResponseTrace } from "@/types/explainability";
import { getEvidenceStrength } from "../trustUtils";

export function EvidenceStrengthBadge({ trace }: { trace: AIResponseTrace | null | undefined }) {
  const evidence = getEvidenceStrength(trace);
  const variant =
    evidence.tone === "success"
      ? "success"
      : evidence.tone === "warning"
        ? "warning"
        : evidence.tone === "pending"
          ? "accent"
          : "outline";

  return <Badge variant={variant}>{evidence.label}</Badge>;
}
