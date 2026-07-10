import { cn } from "@/lib/utils";

export function TabsList({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "inline-flex flex-wrap gap-2 rounded-[var(--radius-lg)] border border-white/50 bg-white/55 p-1 shadow-[var(--shadow-soft)]",
        className
      )}
      {...props}
    />
  );
}

export function TabsTrigger({
  active = false,
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { active?: boolean }) {
  return (
    <button
      className={cn(
        "rounded-[var(--radius-md)] px-3 py-2 text-sm font-medium transition-all duration-200",
        active
          ? "bg-[var(--color-primary)] text-[var(--color-primary-foreground)] shadow-[var(--shadow-soft)]"
          : "text-[var(--color-muted-foreground)] hover:bg-white hover:text-[var(--color-foreground)]",
        className
      )}
      {...props}
    />
  );
}
