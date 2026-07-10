import {
  Bookmark,
  Coins,
  Compass,
  HardDrive,
  LayoutDashboard,
  LogOut,
  Search,
  Settings,
  UserCircle2,
} from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import { Sidebar, type SidebarNavItem, isItemActive } from "@/design-system";
import { Icon } from "@/design-system";
import { useAuth } from "@/features/auth/AuthProvider";
import { useProjectItems } from "@/features/projects/hooks";
import { cn } from "@/lib/utils";
import { useLayout } from "./LayoutProvider";

const mainNavItems: SidebarNavItem[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, match: "exact" },
  { to: "/discovery", label: "Discovery", icon: Compass },
  { to: "/workspace/search", label: "Search", icon: Search },
  { to: "/workspace/bookmarks", label: "Bookmarks", icon: Bookmark },
];

const STORAGE_LIMIT_MB = 5 * 1024;
const CREDITS_TOTAL = 2500;

interface AppSidebarProps {
  collapsed?: boolean;
  className?: string;
  showCollapseToggle?: boolean;
}

export function AppSidebar({
  collapsed: collapsedProp,
  className,
  showCollapseToggle = true,
}: AppSidebarProps) {
  const location = useLocation();
  const { logout } = useAuth();
  const { items: projects } = useProjectItems();
  const { setMobileSidebarOpen, sidebarCollapsed, toggleSidebarCollapsed } = useLayout();

  const collapsed = collapsedProp ?? sidebarCollapsed;

  const storageUsedMb = Math.min(STORAGE_LIMIT_MB, projects.length * 128);
  const storagePercent = Math.round((storageUsedMb / STORAGE_LIMIT_MB) * 100);
  const creditsUsed = Math.min(CREDITS_TOTAL, projects.length * 180 + 320);
  const creditsRemaining = CREDITS_TOTAL - creditsUsed;
  const creditsPercent = Math.round((creditsRemaining / CREDITS_TOTAL) * 100);

  const footerLinks = [
    { to: "/settings", label: "Settings", icon: Settings },
    { to: "/profile", label: "Profile", icon: UserCircle2 },
  ] as const;

  const footer = (
    <div className="space-y-2">
      {/* Settings & Profile */}
      <div className="space-y-1">
        {footerLinks.map((item) => {
          const active = isItemActive(location.pathname, { ...item, match: "exact" });
          return (
            <Link
              key={item.to}
              to={item.to}
              title={collapsed ? item.label : undefined}
              onClick={() => setMobileSidebarOpen(false)}
              data-active={active}
              data-collapsed={collapsed}
              className="ds-sidebar-nav-item"
            >
              <Icon icon={item.icon} size="sm" className={cn("shrink-0", active && "text-secondary")} />
              {!collapsed && <span className="flex-1 truncate">{item.label}</span>}
            </Link>
          );
        })}
      </div>

      {/* Storage & Credits */}
      {!collapsed ? (
        <div className="space-y-3 rounded-[var(--radius-md)] bg-white/[0.04] px-3 py-3">
          <UsageMeter
            icon={HardDrive}
            label="Storage"
            value={`${formatStorage(storageUsedMb)} / 5 GB`}
            percent={storagePercent}
          />
          <UsageMeter
            icon={Coins}
            label="Credits"
            value={`${creditsRemaining.toLocaleString()} left`}
            percent={creditsPercent}
          />
        </div>
      ) : (
        <div className="flex flex-col items-center gap-2 py-1">
          <MiniMeter icon={HardDrive} percent={storagePercent} title={`Storage ${storagePercent}%`} />
          <MiniMeter icon={Coins} percent={creditsPercent} title={`${creditsRemaining} credits left`} />
        </div>
      )}

      {/* Logout */}
      <button
        type="button"
        title={collapsed ? "Log out" : undefined}
        onClick={() => void logout()}
        data-collapsed={collapsed}
        className={cn(
          "ds-sidebar-nav-item w-full text-left",
          "hover:!bg-white/[0.06] hover:!text-[#daf1de]"
        )}
      >
        <Icon icon={LogOut} size="sm" className="shrink-0" />
        {!collapsed && <span>Log out</span>}
      </button>
    </div>
  );

  return (
    <Sidebar
      brand="InsightForge AI"
      tagline="Research workspace"
      items={mainNavItems}
      footer={footer}
      collapsed={collapsed}
      onNavigate={() => setMobileSidebarOpen(false)}
      onToggleCollapse={showCollapseToggle ? toggleSidebarCollapsed : undefined}
      className={className}
    />
  );
}

function UsageMeter({
  icon,
  label,
  value,
  percent,
}: {
  icon: typeof HardDrive;
  label: string;
  value: string;
  percent: number;
}) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-xs font-medium text-[var(--color-shell-muted)]">
          <Icon icon={icon} size="xs" />
          {label}
        </div>
        <span className="text-[0.65rem] text-[var(--color-shell-muted)]">{value}</span>
      </div>
      <div className="ds-sidebar-usage-bar">
        <span style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}

function MiniMeter({
  icon,
  percent,
  title,
}: {
  icon: typeof HardDrive;
  percent: number;
  title: string;
}) {
  return (
    <div
      title={title}
      className="relative flex h-9 w-9 items-center justify-center rounded-[var(--radius-md)] bg-white/[0.05] transition-transform duration-200 hover:scale-105"
    >
      <Icon icon={icon} size="xs" className="text-[var(--color-shell-muted)]" />
      <svg className="absolute inset-0 h-9 w-9 -rotate-90" viewBox="0 0 36 36" aria-hidden>
        <circle cx="18" cy="18" r="15" fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="2" />
        <circle
          cx="18"
          cy="18"
          r="15"
          fill="none"
          stroke="#8eb69b"
          strokeWidth="2"
          strokeDasharray={`${percent} 100`}
          pathLength="100"
          className="transition-all duration-500"
        />
      </svg>
    </div>
  );
}

function formatStorage(mb: number) {
  if (mb >= 1024) {
    return `${(mb / 1024).toFixed(1)} GB`;
  }
  return `${mb} MB`;
}
