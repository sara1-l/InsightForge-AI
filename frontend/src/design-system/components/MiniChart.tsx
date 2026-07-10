import { useMemo } from "react";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";
import { EASE_OUT, reducedTransition } from "../motion/presets";
import { useReducedMotion } from "../motion/useReducedMotion";

export interface MiniChartProps {
  value?: number | string;
  bars?: number;
  className?: string;
  tone?: "accent" | "primary" | "muted";
}

function normalizeValue(value?: number | string) {
  const numeric = typeof value === "number" ? value : Number.parseFloat(String(value ?? "0"));
  return Number.isFinite(numeric) ? numeric : 0;
}

function buildBarHeights(value: number, count: number) {
  return Array.from({ length: count }, (_, index) => {
    const wave = Math.sin((value + 1) * (index + 2) * 0.55) * 0.45 + 0.55;
    const base = Math.min(1, value / 24 + 0.22);
    return Math.max(0.18, Math.min(1, base * wave));
  });
}

const toneClasses = {
  accent: "bg-accent/80",
  primary: "bg-primary/70",
  muted: "bg-muted-foreground/35",
};

export function MiniBarChart({ value, bars = 10, className, tone = "accent" }: MiniChartProps) {
  const reduced = useReducedMotion();
  const heights = useMemo(() => buildBarHeights(normalizeValue(value), bars), [value, bars]);

  return (
    <div className={cn("flex h-8 items-end gap-[3px]", className)} aria-hidden>
      {heights.map((height, index) => (
        <motion.span
          key={index}
          className={cn("w-[3px] origin-bottom rounded-full", toneClasses[tone])}
          initial={reduced ? false : { scaleY: 0.2, opacity: 0.5 }}
          animate={{ scaleY: 1, opacity: 1, height: `${height * 100}%` }}
          transition={
            reduced
              ? reducedTransition(reduced)
              : {
                  delay: index * 0.03,
                  duration: 0.45,
                  ease: EASE_OUT,
                }
          }
        />
      ))}
    </div>
  );
}

export function MiniProgressRing({
  value,
  max = 100,
  className,
}: {
  value: number;
  max?: number;
  className?: string;
}) {
  const reduced = useReducedMotion();
  const percent = max > 0 ? Math.min(100, Math.round((value / max) * 100)) : 0;

  return (
    <svg className={cn("h-10 w-10 -rotate-90", className)} viewBox="0 0 36 36" aria-hidden>
      <circle cx="18" cy="18" r="15" fill="none" stroke="rgba(11,43,38,0.08)" strokeWidth="2.5" />
      <motion.circle
        cx="18"
        cy="18"
        r="15"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.5"
        className="text-accent"
        pathLength="100"
        initial={reduced ? false : { strokeDasharray: "0 100" }}
        animate={{ strokeDasharray: `${percent} 100` }}
        transition={
          reduced
            ? reducedTransition(reduced)
            : { duration: 0.6, ease: EASE_OUT }
        }
      />
    </svg>
  );
}
