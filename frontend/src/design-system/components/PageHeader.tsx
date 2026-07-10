import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { cn } from "@/lib/utils";

export interface PageHeaderProps {
  eyebrow?: string;
  title: string;
  description?: string;
  actions?: ReactNode;
  backHref?: string;
  backLabel?: string;
  meta?: ReactNode;
  className?: string;
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
  backHref,
  backLabel,
  meta,
  className,
}: PageHeaderProps) {
  return (
    <div className={cn("space-y-3", className)}>
      {(backHref || eyebrow) && (
        <div className="flex flex-wrap items-center gap-2">
          {backHref && backLabel && (
            <Link
              to={backHref}
              className="text-xs font-medium text-muted-foreground transition-colors hover:text-foreground"
            >
              {backLabel}
            </Link>
          )}
          {eyebrow && (
            <p className="text-xs font-medium uppercase tracking-[0.12em] text-muted-foreground">
              {eyebrow}
            </p>
          )}
        </div>
      )}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1.5">
          <h1 className="text-2xl font-semibold tracking-tight text-foreground md:text-3xl">
            {title}
          </h1>
          {description && (
            <p className="max-w-2xl text-sm leading-relaxed text-muted-foreground">
              {description}
            </p>
          )}
          {meta && <div className="flex flex-wrap items-center gap-2">{meta}</div>}
        </div>
        {actions && <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div>}
      </div>
    </div>
  );
}
