import { motion, type HTMLMotionProps } from "framer-motion";
import { cn } from "@/lib/utils";
import { reducedTransition } from "../motion/presets";
import { useReducedMotion } from "../motion/useReducedMotion";

export interface SkeletonProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "text" | "circular" | "rectangular";
}

export function Skeleton({ className, variant = "rectangular", ...props }: SkeletonProps) {
  const reduced = useReducedMotion();

  return (
    <motion.div
      className={cn(
        "ds-skeleton bg-muted",
        variant === "text" && "h-4 w-full rounded-[var(--radius-sm)]",
        variant === "circular" && "rounded-full",
        variant === "rectangular" && "rounded-[var(--radius-md)]",
        className
      )}
      animate={reduced ? { opacity: 0.65 } : { opacity: [0.45, 0.72, 0.45] }}
      transition={
        reduced
          ? reducedTransition(reduced)
          : { duration: 1.5, repeat: Infinity, ease: "easeInOut" }
      }
      {...(props as HTMLMotionProps<"div">)}
    />
  );
}
