import { motion } from "framer-motion";
import type { ReactNode } from "react";
import { fadeUp, reducedTransition, reducedVariants } from "./presets";
import { useReducedMotion } from "./useReducedMotion";

export function StaggerList({
  children,
  className,
  stagger = 0.04,
}: {
  children: ReactNode;
  className?: string;
  stagger?: number;
}) {
  const reduced = useReducedMotion();
  const variants = reducedVariants(reduced, {
    animate: {
      transition: { staggerChildren: reduced ? 0 : stagger },
    },
  });

  return (
    <motion.div
      className={className}
      variants={variants}
      initial="initial"
      animate="animate"
    >
      {children}
    </motion.div>
  );
}

export function StaggerItem({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  const reduced = useReducedMotion();
  const variants = reducedVariants(reduced, fadeUp);

  return (
    <motion.div
      className={className}
      variants={variants}
      transition={reducedTransition(reduced)}
    >
      {children}
    </motion.div>
  );
}
