import type { Transition, Variants } from "framer-motion";

/** Smooth ease — fast out, gentle settle */
export const EASE_OUT = [0.22, 1, 0.36, 1] as const;

export const DURATION = {
  fast: 0.16,
  normal: 0.22,
  slow: 0.32,
} as const;

export const springSnappy = {
  type: "spring" as const,
  stiffness: 520,
  damping: 34,
  mass: 0.7,
};

export const springSoft = {
  type: "spring" as const,
  stiffness: 380,
  damping: 32,
  mass: 0.8,
};

export const tweenNormal: Transition = {
  duration: DURATION.normal,
  ease: EASE_OUT,
};

export const fadeUp: Variants = {
  initial: { opacity: 0, y: 8 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -6 },
};

export const fadeIn: Variants = {
  initial: { opacity: 0 },
  animate: { opacity: 1 },
  exit: { opacity: 0 },
};

export const scaleIn: Variants = {
  initial: { opacity: 0, scale: 0.97, y: 6 },
  animate: { opacity: 1, scale: 1, y: 0 },
  exit: { opacity: 0, scale: 0.98, y: 4 },
};

export const slideFromLeft: Variants = {
  initial: { x: "-100%" },
  animate: { x: 0 },
  exit: { x: "-100%" },
};

export function reducedTransition(
  reduced: boolean,
  transition: Transition = tweenNormal
): Transition {
  return reduced ? { duration: 0 } : transition;
}

export function reducedVariants(reduced: boolean, variants: Variants): Variants {
  if (!reduced) return variants;
  return {
    initial: { opacity: 1 },
    animate: { opacity: 1 },
    exit: { opacity: 1 },
  };
}
