import { AnimatePresence, motion } from "framer-motion";
import type { ReactNode } from "react";
import { useLocation } from "react-router-dom";
import { fadeUp, reducedTransition, reducedVariants } from "./presets";
import { useReducedMotion } from "./useReducedMotion";

export function PageTransition({ children }: { children: ReactNode }) {
  const location = useLocation();
  const reduced = useReducedMotion();
  const variants = reducedVariants(reduced, fadeUp);

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={location.pathname}
        variants={variants}
        initial="initial"
        animate="animate"
        exit="exit"
        transition={reducedTransition(reduced)}
        className="page-transition"
      >
        {children}
      </motion.div>
    </AnimatePresence>
  );
}
