import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { motion, type HTMLMotionProps } from "framer-motion";
import { cn } from "@/lib/utils";
import { springSnappy, reducedTransition } from "../motion/presets";
import { useReducedMotion } from "../motion/useReducedMotion";

export const buttonVariants = cva(
  [
    "inline-flex items-center justify-center gap-2 whitespace-nowrap",
    "rounded-[var(--radius-md)] text-sm font-medium",
    "transition-colors duration-200 ease-out",
    "ds-focus-ring",
    "disabled:pointer-events-none disabled:opacity-50",
  ].join(" "),
  {
    variants: {
      variant: {
        default:
          "bg-primary text-primary-foreground shadow-[var(--shadow-sm)] hover:bg-primary/90 active:bg-primary/95",
        primary:
          "bg-primary text-primary-foreground shadow-[var(--shadow-sm)] hover:bg-primary/90 active:bg-primary/95",
        secondary:
          "bg-secondary text-secondary-foreground shadow-[var(--shadow-sm)] hover:bg-secondary/90 active:bg-secondary/95",
        accent:
          "bg-accent text-accent-foreground shadow-[var(--shadow-sm)] hover:bg-accent/90 active:bg-accent/95",
        outline:
          "border border-[var(--color-border)] bg-white/70 text-foreground shadow-[var(--shadow-xs)] hover:border-accent/35 hover:bg-white active:bg-white/90",
        ghost:
          "text-muted-foreground hover:bg-muted/80 hover:text-foreground active:bg-muted",
        destructive:
          "bg-destructive text-destructive-foreground shadow-[var(--shadow-sm)] hover:bg-destructive/90 active:bg-destructive/95",
        surface:
          "bg-surface text-[var(--color-shell-foreground)] shadow-[var(--shadow-sm)] hover:bg-surface/90 active:bg-surface/95",
      },
      size: {
        default: "h-10 px-4",
        sm: "h-9 px-3 text-xs",
        md: "h-10 px-4",
        lg: "h-11 px-6 text-base",
        icon: "h-10 w-10",
        "icon-sm": "h-9 w-9",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "md",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

const MotionButton = motion.button;

function ButtonInner(
  { className, variant, size, asChild = false, ...props }: ButtonProps,
  ref: React.ForwardedRef<HTMLButtonElement>
) {
  const reduced = useReducedMotion();
  const hoverLift = variant !== "ghost" && variant !== "outline";

  if (asChild) {
    return (
      <Slot className={cn(buttonVariants({ variant, size }), className)} ref={ref} {...props} />
    );
  }

  return (
    <MotionButton
      ref={ref}
      className={cn(buttonVariants({ variant, size }), className)}
      whileTap={reduced ? undefined : { scale: 0.98 }}
      whileHover={
        reduced
          ? undefined
          : hoverLift
            ? { y: -1, boxShadow: "var(--shadow-md)" }
            : { opacity: 0.92 }
      }
      transition={reduced ? reducedTransition(reduced) : springSnappy}
      {...(props as HTMLMotionProps<"button">)}
    />
  );
}

export const Button = React.forwardRef(ButtonInner);
Button.displayName = "Button";
