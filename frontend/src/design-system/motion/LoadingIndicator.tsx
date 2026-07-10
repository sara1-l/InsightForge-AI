import { motion } from "framer-motion";
import { cn } from "@/lib/utils";
import { reducedTransition } from "./presets";
import { useReducedMotion } from "./useReducedMotion";

export function LoadingIndicator({
  className,
  label = "Loading",
  size = "md",
}: {
  className?: string;
  label?: string;
  size?: "sm" | "md" | "lg";
}) {
  const reduced = useReducedMotion();
  const dotSize = size === "sm" ? "h-1.5 w-1.5" : size === "lg" ? "h-2.5 w-2.5" : "h-2 w-2";

  return (
    <div className={cn("inline-flex items-center gap-2", className)} role="status" aria-label={label}>
      <div className="flex items-center gap-1">
        {[0, 1, 2].map((index) => (
          <motion.span
            key={index}
            className={cn("rounded-full bg-accent", dotSize)}
            animate={reduced ? { opacity: 0.6 } : { opacity: [0.35, 1, 0.35], y: [0, -2, 0] }}
            transition={
              reduced
                ? reducedTransition(reduced)
                : {
                    duration: 0.9,
                    repeat: Infinity,
                    ease: "easeInOut",
                    delay: index * 0.14,
                  }
            }
          />
        ))}
      </div>
      <span className="sr-only">{label}</span>
    </div>
  );
}

export function LoadingSpinner({
  className,
  size = 20,
}: {
  className?: string;
  size?: number;
}) {
  const reduced = useReducedMotion();

  return (
    <motion.svg
      className={cn("text-accent", className)}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      animate={reduced ? undefined : { rotate: 360 }}
      transition={
        reduced
          ? reducedTransition(reduced)
          : { duration: 0.9, repeat: Infinity, ease: "linear" }
      }
      aria-hidden
    >
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.2" strokeWidth="2.5" />
      <path
        d="M21 12a9 9 0 0 0-9-9"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
      />
    </motion.svg>
  );
}
