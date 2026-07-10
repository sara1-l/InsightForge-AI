import {
  Bot,
  ChevronLeft,
  ChevronRight,
  Compass,
  FileText,
  LayoutDashboard,
  MessageSquare,
  Search,
  Sparkles,
} from "lucide-react";
import { Link, useLocation, useParams } from "react-router-dom";
import { Button, Icon } from "@/design-system";
import { cn } from "@/lib/utils";
import { useLayout } from "./LayoutProvider";

interface ContextLink {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
}

export function ProjectContextPanel() {
  const { id = "" } = useParams();
  const location = useLocation();
  const { projectPanelCollapsed, toggleProjectPanelCollapsed } = useLayout();

  if (!id) return null;

  const links: ContextLink[] = [
    { to: `/projects/${id}`, label: "Overview", icon: LayoutDashboard },
    { to: `/projects/${id}/discovery`, label: "Discovery", icon: Compass },
    { to: `/projects/${id}/agent`, label: "AI Agent", icon: Bot },
    { to: `/projects/${id}/chat`, label: "Chat", icon: MessageSquare },
    { to: `/projects/${id}/reports`, label: "Reports", icon: FileText },
    { to: `/projects/${id}/insights`, label: "Insights", icon: Sparkles },
    { to: `/projects/${id}/search`, label: "Search", icon: Search },
  ];

  return (
    <aside
      className={cn(
        "sticky top-0 hidden h-full shrink-0 self-stretch border-l border-border/50 bg-white/50 backdrop-blur-md transition-[width] duration-200 xl:flex xl:flex-col",
        projectPanelCollapsed ? "w-12" : "w-[176px]"
      )}
      aria-label="Project quick navigation"
    >
      <div
        className={cn(
          "flex items-center border-b border-border/50 px-2 py-2.5",
          projectPanelCollapsed ? "justify-center" : "justify-between gap-1 px-3"
        )}
      >
        {!projectPanelCollapsed && (
          <p className="truncate text-[0.65rem] font-semibold uppercase tracking-[0.12em] text-muted-foreground">
            Navigate
          </p>
        )}
        <Button
          variant="ghost"
          size="icon-sm"
          onClick={toggleProjectPanelCollapsed}
          aria-label={projectPanelCollapsed ? "Expand project navigation" : "Collapse project navigation"}
          className="h-7 w-7 shrink-0"
        >
          {projectPanelCollapsed ? (
            <ChevronLeft className="h-3.5 w-3.5" />
          ) : (
            <ChevronRight className="h-3.5 w-3.5" />
          )}
        </Button>
      </div>

      <nav className="flex flex-col gap-0.5 p-1.5">
        {links.map((link) => {
          const active =
            link.to === `/projects/${id}`
              ? location.pathname === link.to
              : location.pathname === link.to || location.pathname.startsWith(`${link.to}/`);

          return (
            <Link
              key={link.to}
              to={link.to}
              title={link.label}
              aria-current={active ? "page" : undefined}
              className={cn(
                "flex items-center gap-2 rounded-[var(--radius-md)] px-2 py-1.5 text-xs font-medium transition-colors",
                projectPanelCollapsed && "justify-center px-0",
                active
                  ? "bg-primary text-primary-foreground shadow-[var(--shadow-xs)]"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              )}
            >
              <Icon icon={link.icon} size="sm" className="shrink-0" />
              {!projectPanelCollapsed && <span className="truncate">{link.label}</span>}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
