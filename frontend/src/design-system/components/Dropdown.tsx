import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import * as React from "react";
import { cn } from "@/lib/utils";

export const Dropdown = DropdownMenu.Root;
export const DropdownTrigger = DropdownMenu.Trigger;
export const DropdownGroup = DropdownMenu.Group;
export const DropdownPortal = DropdownMenu.Portal;

export interface DropdownContentProps extends React.ComponentPropsWithoutRef<typeof DropdownMenu.Content> {
  align?: "start" | "center" | "end";
  sideOffset?: number;
}

export function DropdownContent({
  className,
  align = "end",
  sideOffset = 8,
  children,
  ...props
}: DropdownContentProps) {
  return (
    <DropdownMenu.Portal>
      <DropdownMenu.Content
        align={align}
        sideOffset={sideOffset}
        className={cn(
          "z-50 min-w-[12rem] overflow-hidden rounded-[var(--radius-lg)] border border-border",
          "bg-card p-1.5 text-foreground shadow-[var(--shadow-lg)]",
          "ds-fade-in",
          className
        )}
        {...props}
      >
        {children}
      </DropdownMenu.Content>
    </DropdownMenu.Portal>
  );
}

export interface DropdownItemProps extends React.ComponentPropsWithoutRef<typeof DropdownMenu.Item> {
  inset?: boolean;
  destructive?: boolean;
}

export function DropdownItem({
  className,
  inset,
  destructive,
  ...props
}: DropdownItemProps) {
  return (
    <DropdownMenu.Item
      className={cn(
        "relative flex cursor-pointer select-none items-center rounded-[var(--radius-md)] px-3 py-2 text-sm outline-none",
        "transition-colors focus:bg-muted data-[disabled]:pointer-events-none data-[disabled]:opacity-50",
        inset && "pl-8",
        destructive && "text-destructive focus:bg-destructive/10",
        className
      )}
      {...props}
    />
  );
}

export function DropdownLabel({
  className,
  ...props
}: React.ComponentPropsWithoutRef<typeof DropdownMenu.Label>) {
  return (
    <DropdownMenu.Label
      className={cn("px-3 py-2 text-xs font-medium uppercase tracking-wider text-muted-foreground", className)}
      {...props}
    />
  );
}

export function DropdownSeparator({
  className,
  ...props
}: React.ComponentPropsWithoutRef<typeof DropdownMenu.Separator>) {
  return (
    <DropdownMenu.Separator
      className={cn("my-1 h-px bg-border", className)}
      {...props}
    />
  );
}
