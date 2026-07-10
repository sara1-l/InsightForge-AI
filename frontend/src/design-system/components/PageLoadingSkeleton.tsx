import { cn } from "@/lib/utils";
import { Skeleton } from "./Skeleton";

export interface PageLoadingSkeletonProps {
  /** Number of content rows to show */
  rows?: number;
  className?: string;
}

export function PageLoadingSkeleton({ rows = 3, className }: PageLoadingSkeletonProps) {
  return (
    <div className={cn("space-y-4", className)} aria-busy="true" aria-label="Loading content">
      <Skeleton className="h-8 w-48" />
      <Skeleton className="h-4 w-72 max-w-full" />
      <div className="space-y-3 pt-2">
        {Array.from({ length: rows }).map((_, index) => (
          <Skeleton key={index} className="h-14 w-full rounded-[var(--radius-lg)]" />
        ))}
      </div>
    </div>
  );
}

export function CardGridSkeleton({
  count = 6,
  className,
}: {
  count?: number;
  className?: string;
}) {
  return (
    <div
      className={cn("grid gap-3 sm:grid-cols-2 lg:grid-cols-3", className)}
      aria-busy="true"
      aria-label="Loading items"
    >
      {Array.from({ length: count }).map((_, index) => (
        <Skeleton key={index} className="h-28 rounded-[var(--radius-xl)]" />
      ))}
    </div>
  );
}
