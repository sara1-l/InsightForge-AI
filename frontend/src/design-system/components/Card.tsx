import type { LucideIcon } from "lucide-react";
import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { motion, type HTMLMotionProps } from "framer-motion";
import { cn } from "@/lib/utils";
import { fadeUp, reducedTransition, reducedVariants } from "../motion/presets";
import { useReducedMotion } from "../motion/useReducedMotion";
import { Icon } from "./Icon";

const cardVariants = cva(["ds-card text-card-foreground"], {
  variants: {
    variant: {
      default: "ds-card-surface",
      elevated: "ds-card-elevated",
      surface: "border-0 bg-surface text-[var(--color-shell-foreground)] shadow-[var(--shadow-md)]",
      solid: "ds-card-surface",
      interactive: "ds-card-surface ds-card-hover cursor-pointer",
      ghost: "border-0 bg-transparent shadow-none",
    },
    padding: {
      none: "",
      sm: "p-3",
      md: "p-4",
      lg: "p-5",
    },
  },
  defaultVariants: {
    variant: "default",
    padding: "none",
  },
});

export interface CardProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof cardVariants> {
  hoverable?: boolean;
  /** Subtle fade-in on mount */
  animateOnMount?: boolean;
}

const MotionCard = motion.div;

function CardInner(
  { className, variant, padding, hoverable, animateOnMount = false, ...props }: CardProps,
  ref: React.ForwardedRef<HTMLDivElement>
) {
  const reduced = useReducedMotion();
  const variants = reducedVariants(reduced, fadeUp);

  return (
    <MotionCard
      ref={ref}
      className={cn(
        cardVariants({ variant, padding }),
        hoverable && "ds-card-hover",
        className
      )}
      initial={animateOnMount ? "initial" : false}
      animate="animate"
      variants={variants}
      transition={reducedTransition(reduced)}
      whileHover={
        reduced || !hoverable
          ? undefined
          : { y: -2, boxShadow: "var(--shadow-md)" }
      }
      {...(props as HTMLMotionProps<"div">)}
    />
  );
}

export const Card = React.forwardRef(CardInner);
Card.displayName = "Card";

export const CardHeader = React.forwardRef<
  HTMLDivElement,
  React.HTMLAttributes<HTMLDivElement> & { icon?: LucideIcon }
>(({ className, icon, children, ...props }, ref) => (
  <div ref={ref} className={cn("flex flex-col gap-1.5 p-4 pb-0", className)} {...props}>
    {icon && (
      <div className="mb-0.5 flex h-8 w-8 items-center justify-center rounded-[var(--radius-md)] bg-muted/80 text-secondary">
        <Icon icon={icon} size="sm" />
      </div>
    )}
    {children}
  </div>
));
CardHeader.displayName = "CardHeader";

export const CardTitle = React.forwardRef<
  HTMLHeadingElement,
  React.HTMLAttributes<HTMLHeadingElement>
>(({ className, ...props }, ref) => (
  <h3
    ref={ref}
    className={cn("text-base font-semibold leading-tight tracking-tight text-foreground", className)}
    {...props}
  />
));
CardTitle.displayName = "CardTitle";

export const CardDescription = React.forwardRef<
  HTMLParagraphElement,
  React.HTMLAttributes<HTMLParagraphElement>
>(({ className, ...props }, ref) => (
  <p
    ref={ref}
    className={cn("text-xs leading-relaxed text-muted-foreground", className)}
    {...props}
  />
));
CardDescription.displayName = "CardDescription";

export const CardContent = React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(
  ({ className, ...props }, ref) => (
    <div ref={ref} className={cn("p-4 pt-2", className)} {...props} />
  )
);
CardContent.displayName = "CardContent";

export const CardFooter = React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(
  ({ className, ...props }, ref) => (
    <div ref={ref} className={cn("flex items-center gap-2 p-4 pt-0", className)} {...props} />
  )
);
CardFooter.displayName = "CardFooter";

export function CardIcon({
  icon,
  className,
}: {
  icon: LucideIcon;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex h-8 w-8 items-center justify-center rounded-[var(--radius-md)] bg-muted/80 text-secondary",
        className
      )}
    >
      <Icon icon={icon} size="sm" />
    </div>
  );
}
