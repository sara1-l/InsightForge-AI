import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { iconSizes } from "../tokens";

export interface IconProps {
  icon: LucideIcon;
  size?: keyof typeof iconSizes;
  className?: string;
  strokeWidth?: number;
}

export function Icon({ icon: LucideIcon, size = "md", className, strokeWidth = 1.75 }: IconProps) {
  return (
    <LucideIcon
      className={cn("shrink-0", iconSizes[size], className)}
      strokeWidth={strokeWidth}
      aria-hidden
    />
  );
}
