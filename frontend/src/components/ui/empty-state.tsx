import type { LucideIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { EmptyState as DesignSystemEmptyState } from "@/design-system";

export function EmptyState({
  icon: Icon,
  title,
  description,
  actionLabel,
  onAction,
  className,
}: {
  icon: LucideIcon;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  className?: string;
}) {
  return (
    <DesignSystemEmptyState
      icon={Icon}
      title={title}
      description={description}
      className={className}
      action={
        actionLabel && onAction ? <Button onClick={onAction}>{actionLabel}</Button> : undefined
      }
    />
  );
}
