import { AlertTriangle } from "lucide-react";
import type { AIResponseTrace } from "@/types/explainability";
import { shouldWarnHallucinationRisk } from "../trustUtils";

export function HallucinationWarning({
  trace,
}: {
  trace: AIResponseTrace | null | undefined;
}) {
  if (!trace || !shouldWarnHallucinationRisk(trace)) return null;

  return (
    <div className="flex items-start gap-2 rounded-[var(--radius-lg)] border border-warning/30 bg-warning/10 p-3 text-sm text-warning">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <p>
        This answer may not be fully supported by the uploaded documents. Review cited
        passages before relying on this response.
      </p>
    </div>
  );
}
