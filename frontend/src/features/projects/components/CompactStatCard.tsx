import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { Icon } from "@/design-system";

export interface CompactStatCardProps {
  label: string;
  value: number | string | undefined;
  icon: LucideIcon;
  className?: string;
}

export function CompactStatCard({ label, value, icon, className }: CompactStatCardProps) {
  const display = value ?? "—";

  return (
    <div
      className={cn(
        "ds-card-surface flex items-center gap-3 rounded-[var(--radius-lg)] border border-border/50 px-3 py-2.5 transition-all duration-200 hover:border-accent/20 hover:shadow-[var(--shadow-sm)]",
        className
      )}
    >
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[var(--radius-md)] bg-muted/70 text-secondary">
        <Icon icon={icon} size="sm" />
      </div>
      <div className="min-w-0 flex-1">
        <p className="truncate text-xs font-medium text-muted-foreground">{label}</p>
        <p className="text-xl font-semibold leading-tight tracking-tight text-foreground">{display}</p>
      </div>
    </div>
  );
}
