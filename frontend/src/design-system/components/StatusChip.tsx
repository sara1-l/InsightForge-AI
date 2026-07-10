import { cva, type VariantProps } from "class-variance-authority";
import * as React from "react";
import { cn } from "@/lib/utils";

const statusChipVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium",
  {
    variants: {
      status: {
        success: "border-success/25 bg-success/10 text-success",
        warning: "border-warning/25 bg-warning/10 text-warning",
        error: "border-destructive/25 bg-destructive/10 text-destructive",
        info: "border-info/25 bg-info/10 text-info",
        neutral: "border-border bg-muted text-muted-foreground",
        pending: "border-accent/30 bg-accent/15 text-secondary",
      },
    },
    defaultVariants: {
      status: "neutral",
    },
  }
);

export interface StatusChipProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof statusChipVariants> {
  dot?: boolean;
}

export function StatusChip({ className, status, dot = true, children, ...props }: StatusChipProps) {
  return (
    <span className={cn(statusChipVariants({ status }), className)} {...props}>
      {dot && (
        <span
          className={cn(
            "h-1.5 w-1.5 rounded-full",
            status === "success" && "bg-success",
            status === "warning" && "bg-warning",
            status === "error" && "bg-destructive",
            status === "info" && "bg-info",
            status === "pending" && "bg-accent",
            status === "neutral" && "bg-muted-foreground"
          )}
        />
      )}
      {children}
    </span>
  );
}
