import { CheckCircle2, FileDown, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

interface DiscoveryImportOverlayProps {
  active: boolean;
  success: boolean;
  count: number;
}

export function DiscoveryImportOverlay({ active, success, count }: DiscoveryImportOverlayProps) {
  if (!active && !success) return null;

  return (
    <div className="pointer-events-none fixed inset-0 z-50 flex items-center justify-center bg-background/40 backdrop-blur-[2px]">
      <div
        className={cn(
          "relative flex min-w-[280px] flex-col items-center gap-4 rounded-[var(--radius-xl)] border border-border/60 bg-white/90 px-8 py-7 shadow-[var(--shadow-xl)]",
          success ? "discovery-import-success" : "discovery-import-active"
        )}
      >
        {!success ? (
          <>
            <div className="relative flex h-16 w-16 items-center justify-center">
              <Loader2 className="h-10 w-10 animate-spin text-primary" />
              <FileDown className="discovery-import-fly absolute h-5 w-5 text-secondary" />
              <FileDown className="discovery-import-fly discovery-import-fly-delay absolute h-4 w-4 text-accent" />
            </div>
            <div className="text-center">
              <p className="font-display text-base font-semibold text-foreground">Importing papers</p>
              <p className="mt-1 text-sm text-muted-foreground">
                Adding {count} resource{count === 1 ? "" : "s"} to your project…
              </p>
            </div>
          </>
        ) : (
          <>
            <CheckCircle2 className="h-12 w-12 text-success" />
            <div className="text-center">
              <p className="font-display text-base font-semibold text-foreground">Import started</p>
              <p className="mt-1 text-sm text-muted-foreground">
                {count} document{count === 1 ? "" : "s"} queued for processing
              </p>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
