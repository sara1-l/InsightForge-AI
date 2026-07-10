import { Search } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/utils";
import { Icon } from "./Icon";

export interface SearchBarProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, "size"> {
  onSearch?: (value: string) => void;
  onOpenCommand?: () => void;
  size?: "sm" | "md" | "lg";
  variant?: "default" | "glass" | "pill";
  showShortcut?: boolean;
  containerClassName?: string;
}

const sizeClasses = {
  sm: "h-10 text-sm",
  md: "h-11 text-sm",
  lg: "h-12 text-base",
};

const variantClasses = {
  default: "rounded-[var(--radius-md)] border border-[var(--color-input)] bg-white/70 shadow-[var(--shadow-xs)]",
  glass:
    "rounded-full border border-white/50 bg-white/45 shadow-[var(--shadow-sm)] backdrop-blur-md",
  pill:
    "rounded-full border border-white/40 bg-white/50 shadow-[var(--shadow-xs)] backdrop-blur-lg",
};

export function SearchBar({
  className,
  containerClassName,
  size = "md",
  variant = "default",
  placeholder = "Search...",
  showShortcut = false,
  onSearch,
  onOpenCommand,
  onKeyDown,
  onFocus,
  readOnly,
  ...props
}: SearchBarProps) {
  function handleKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    onKeyDown?.(event);
    if (event.key === "Enter" && onSearch) {
      onSearch(event.currentTarget.value);
    }
  }

  const isCommandTrigger = Boolean(onOpenCommand);

  return (
    <div className={cn("relative w-full", containerClassName)}>
      <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-4 text-muted-foreground">
        <Icon icon={Search} size="sm" />
      </div>
      <input
        type="search"
        placeholder={placeholder}
        readOnly={isCommandTrigger || readOnly}
        className={cn(
          "w-full pl-11 text-foreground",
          showShortcut || isCommandTrigger ? "pr-24" : "pr-4",
          "placeholder:text-muted-foreground",
          "transition-all duration-300 ease-out",
          "focus:border-accent focus:bg-white/80 focus:outline-none focus:ring-4 focus:ring-[var(--color-ring)]",
          "disabled:cursor-not-allowed disabled:opacity-50",
          sizeClasses[size],
          variantClasses[variant],
          isCommandTrigger && "cursor-pointer",
          className
        )}
        onKeyDown={handleKeyDown}
        onFocus={(event) => {
          onFocus?.(event);
          if (isCommandTrigger) {
            event.target.blur();
            onOpenCommand?.();
          }
        }}
        onClick={() => {
          if (isCommandTrigger) onOpenCommand?.();
        }}
        {...props}
      />
      {(showShortcut || isCommandTrigger) && (
        <kbd className="pointer-events-none absolute inset-y-0 right-3 my-auto hidden h-6 items-center gap-0.5 rounded-full border border-border/60 bg-white/60 px-2 text-[0.65rem] font-medium text-muted-foreground shadow-[var(--shadow-xs)] sm:flex">
          <span>Ctrl</span>
          <span>K</span>
        </kbd>
      )}
    </div>
  );
}
