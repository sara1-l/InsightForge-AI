import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";
import { Card, CardIcon } from "./Card";

export interface EmptyStateProps {
  icon?: LucideIcon;
  title: string;
  description?: string;
  action?: ReactNode;
  className?: string;
}

export function EmptyState({ icon, title, description, action, className }: EmptyStateProps) {
  return (
    <Card
      variant="default"
      padding="sm"
      className={cn(
        "flex min-h-[160px] flex-col items-center justify-center border border-dashed border-border/70 bg-white/50 px-5 py-8 text-center shadow-[var(--shadow-xs)]",
        className
      )}
    >
      {icon && <CardIcon icon={icon} className="mb-3 h-10 w-10" />}
      <h3 className="text-base font-semibold tracking-tight text-foreground">{title}</h3>
      {description && (
        <p className="mt-1.5 max-w-md text-sm leading-relaxed text-muted-foreground">{description}</p>
      )}
      {action && <div className="mt-4">{action}</div>}
    </Card>
  );
}
