import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { Card, CardIcon } from "./Card";
import { MiniBarChart } from "./MiniChart";

export interface StatCardProps {
  label: string;
  value: string | number;
  icon?: LucideIcon;
  className?: string;
}

export function StatCard({ label, value, icon, className }: StatCardProps) {
  return (
    <Card variant="elevated" padding="md" hoverable animateOnMount className={cn(className)}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-3xl font-semibold tracking-tight text-foreground">{value}</p>
          <p className="mt-1 text-xs font-medium text-muted-foreground">{label}</p>
          <MiniBarChart value={value} className="mt-4" />
        </div>
        {icon && <CardIcon icon={icon} />}
      </div>
    </Card>
  );
}
