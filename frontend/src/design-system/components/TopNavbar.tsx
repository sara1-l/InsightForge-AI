import type { ReactNode } from "react";
import { cn } from "@/lib/utils";
import { SearchBar } from "./SearchBar";

export interface TopNavbarProps {
  title?: string;
  eyebrow?: string;
  searchPlaceholder?: string;
  onSearch?: (value: string) => void;
  onOpenSearchCommand?: () => void;
  leftSlot?: ReactNode;
  centerSlot?: ReactNode;
  rightSlot?: ReactNode;
  className?: string;
  showSearch?: boolean;
}

export function TopNavbar({
  title,
  eyebrow,
  searchPlaceholder = "Search workspace...",
  onSearch,
  onOpenSearchCommand,
  leftSlot,
  centerSlot,
  rightSlot,
  className,
  showSearch = true,
}: TopNavbarProps) {
  return (
    <header
      className={cn(
        "ds-topnav-glass sticky top-0 z-30 shrink-0",
        className
      )}
    >
      <div className="grid h-[4.25rem] grid-cols-1 items-center gap-3 px-4 md:h-[4.5rem] md:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)_auto] md:gap-4 md:px-6">
        <div className="flex min-w-0 items-center gap-3">
          {leftSlot}
          {(eyebrow || title) && (
            <div className="min-w-0">
              {eyebrow && (
                <p className="text-xs uppercase tracking-[0.16em] text-muted-foreground">{eyebrow}</p>
              )}
              {title && <h1 className="truncate text-lg font-semibold text-foreground">{title}</h1>}
            </div>
          )}
        </div>

        <div className="hidden min-w-0 md:flex md:justify-center">
          {centerSlot ??
            (showSearch && (
              <div className="w-full max-w-2xl">
                <SearchBar
                  variant="pill"
                  placeholder={searchPlaceholder}
                  onSearch={onSearch}
                  onOpenCommand={onOpenSearchCommand}
                  showShortcut={Boolean(onOpenSearchCommand)}
                />
              </div>
            ))}
        </div>

        <div className="flex shrink-0 items-center justify-end gap-1 sm:gap-1.5">{rightSlot}</div>
      </div>
    </header>
  );
}
