import * as React from "react";
import { cn } from "@/lib/utils";

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  hint?: string;
  error?: string;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ className, label, hint, error, id, ...props }, ref) => {
    const inputId = id ?? label?.toLowerCase().replace(/\s+/g, "-");

    const input = (
      <input
        ref={ref}
        id={inputId}
        className={cn(
          "flex h-11 w-full rounded-[var(--radius-lg)] border border-border/60",
          "bg-white/80 px-3.5 text-sm text-foreground shadow-[var(--shadow-xs)]",
          "placeholder:text-muted-foreground",
          "transition-all duration-200 ease-out",
          "focus:border-accent focus:bg-white focus:outline-none focus:ring-4 focus:ring-[var(--color-ring)]",
          "disabled:cursor-not-allowed disabled:opacity-50",
          error && "border-destructive focus:border-destructive focus:ring-destructive/20",
          className
        )}
        {...props}
      />
    );

    if (!label && !hint && !error) {
      return input;
    }

    return (
      <div className="space-y-2">
        {label && (
          <label htmlFor={inputId} className="text-sm font-medium text-foreground">
            {label}
          </label>
        )}
        {input}
        {error ? (
          <p className="text-xs text-destructive">{error}</p>
        ) : hint ? (
          <p className="text-xs text-muted-foreground">{hint}</p>
        ) : null}
      </div>
    );
  }
);
Input.displayName = "Input";
