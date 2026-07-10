import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { motion } from "framer-motion";
import { Link, useLocation } from "react-router-dom";
import { cn } from "@/lib/utils";
import { springSoft, reducedTransition } from "../motion/presets";
import { useReducedMotion } from "../motion/useReducedMotion";
import { Icon } from "./Icon";

export interface SidebarNavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  badge?: string | number;
  match?: "exact" | "prefix";
}

export interface SidebarProps {
  brand?: string;
  tagline?: string;
  items: SidebarNavItem[];
  footer?: ReactNode;
  className?: string;
  collapsed?: boolean;
  onToggleCollapse?: () => void;
  onNavigate?: () => void;
}

function isItemActive(pathname: string, item: SidebarNavItem) {
  if (item.match === "exact") {
    return pathname === item.to;
  }
  if (item.to === "/") {
    return pathname === "/";
  }
  return pathname === item.to || pathname.startsWith(`${item.to}/`);
}

export function Sidebar({
  brand = "InsightForge AI",
  tagline,
  items,
  footer,
  className,
  collapsed = false,
  onToggleCollapse,
  onNavigate,
}: SidebarProps) {
  const location = useLocation();
  const reduced = useReducedMotion();

  return (
    <motion.aside
      className={cn(
        "ds-sidebar flex h-full flex-col overflow-hidden shadow-[var(--shadow-lg)]",
        className
      )}
      animate={{ width: collapsed ? 76 : 272 }}
      transition={reduced ? reducedTransition(reduced) : springSoft}
    >
      <div className={cn("flex items-center gap-3 px-4 pt-5", collapsed ? "justify-center pb-4" : "pb-5")}>
        <Link
          to="/"
          onClick={onNavigate}
          className={cn("flex min-w-0 items-center gap-3", collapsed && "justify-center")}
          title={collapsed ? brand : undefined}
        >
          <motion.div
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[var(--radius-md)] bg-accent text-sm font-bold text-accent-foreground shadow-[0_8px_20px_rgba(142,182,155,0.25)]"
            whileHover={reduced ? undefined : { scale: 1.04 }}
            whileTap={reduced ? undefined : { scale: 0.97 }}
            transition={reduced ? reducedTransition(reduced) : springSoft}
          >
            IF
          </motion.div>
          {!collapsed && (
            <motion.div
              className="min-w-0"
              initial={false}
              animate={{ opacity: 1, x: 0 }}
              transition={reducedTransition(reduced)}
            >
              <p className="truncate text-base font-semibold text-[var(--color-shell-foreground)]">{brand}</p>
              {tagline && (
                <p className="mt-0.5 truncate text-xs text-[var(--color-shell-muted)]">{tagline}</p>
              )}
            </motion.div>
          )}
        </Link>
      </div>

      <nav className="relative flex-1 space-y-1 overflow-hidden px-3 py-2">
        {items.map((item) => {
          const active = isItemActive(location.pathname, item);
          return (
            <Link
              key={item.to}
              to={item.to}
              title={collapsed ? item.label : undefined}
              onClick={onNavigate}
              data-active={active}
              data-collapsed={collapsed}
              className="ds-sidebar-nav-item"
            >
              {active && (
                <motion.span
                  layoutId="sidebar-active-pill"
                  className="absolute inset-0 rounded-[var(--radius-md)] bg-[rgba(218,241,222,0.94)] shadow-[0_8px_24px_rgba(5,31,32,0.18)]"
                  transition={reduced ? reducedTransition(reduced) : springSoft}
                  aria-hidden
                />
              )}
              <Icon
                icon={item.icon}
                size="sm"
                className={cn("relative z-[1] shrink-0 transition-colors duration-200", active && "text-secondary")}
              />
              {!collapsed && <span className="relative z-[1] flex-1 truncate">{item.label}</span>}
              {!collapsed && item.badge != null && (
                <span className="relative z-[1] rounded-full bg-white/15 px-2 py-0.5 text-[0.65rem] font-medium">
                  {item.badge}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      {footer && (
        <div className={cn("mt-auto space-y-3 px-3 pb-4", collapsed && "px-2")}>
          {footer}
        </div>
      )}

      {onToggleCollapse && (
        <div className={cn("px-3 pb-4", collapsed && "flex justify-center")}>
          <motion.button
            type="button"
            onClick={onToggleCollapse}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className={cn(
              "ds-sidebar-collapse-btn flex h-9 w-full items-center justify-center gap-2 rounded-[var(--radius-md)] text-xs font-medium text-[var(--color-shell-muted)]",
              collapsed && "w-10"
            )}
            whileHover={reduced ? undefined : { scale: 1.04 }}
            whileTap={reduced ? undefined : { scale: 0.97 }}
            transition={reduced ? reducedTransition(reduced) : springSoft}
          >
            {collapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <>
                <ChevronLeft className="h-4 w-4" />
                <span>Collapse</span>
              </>
            )}
          </motion.button>
        </div>
      )}
    </motion.aside>
  );
}

export { isItemActive };
