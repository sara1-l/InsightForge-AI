import {
  Bell,
  Menu,
  Moon,
  Search,
  Sun,
  UserCircle2,
  Settings,
  LogOut,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useCallback, useState } from "react";
import {
  Button,
  Dropdown,
  DropdownContent,
  DropdownItem,
  DropdownLabel,
  DropdownSeparator,
  DropdownTrigger,
  Icon,
  SearchBar,
  TopNavbar,
} from "@/design-system";
import { useAuth } from "@/features/auth/AuthProvider";
import { useTheme } from "@/features/settings/ThemeProvider";
import { Breadcrumbs } from "./Breadcrumbs";
import { GlobalSearchCommand, useGlobalSearchShortcut } from "./GlobalSearchCommand";
import { useLayout } from "./LayoutProvider";
import { useBreadcrumbs } from "./useBreadcrumbs";

function getInitials(name?: string | null, email?: string) {
  const source = name?.trim() || email || "?";
  const parts = source.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

export function AppTopbar() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const { toggleMobileSidebar } = useLayout();
  const breadcrumbs = useBreadcrumbs();
  const [commandOpen, setCommandOpen] = useState(false);

  const openCommand = useCallback(() => setCommandOpen(true), []);
  const closeCommand = useCallback(() => setCommandOpen(false), []);

  useGlobalSearchShortcut(openCommand);

  function handleSearch(value: string) {
    const query = value.trim();
    if (!query) {
      openCommand();
      return;
    }
    navigate(`/workspace/search?q=${encodeURIComponent(query)}`);
  }

  const initials = getInitials(user?.full_name, user?.email);

  return (
    <>
      <TopNavbar
        showSearch={false}
        onOpenSearchCommand={openCommand}
        leftSlot={
          <>
            <Button
              variant="ghost"
              size="icon"
              className="md:hidden"
              onClick={toggleMobileSidebar}
              aria-label="Open navigation"
            >
              <Icon icon={Menu} size="sm" />
            </Button>
            <div className="hidden min-w-0 sm:block">
              <Breadcrumbs items={breadcrumbs} />
            </div>
          </>
        }
        centerSlot={
          <SearchBar
            variant="pill"
            placeholder="Search projects, documents, and notes..."
            onSearch={handleSearch}
            onOpenCommand={openCommand}
            showShortcut
          />
        }
        rightSlot={
          <>
            <Button
              variant="ghost"
              size="icon"
              className="md:hidden"
              onClick={openCommand}
              aria-label="Search"
            >
              <Icon icon={Search} size="sm" />
            </Button>

            <Dropdown>
              <DropdownTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="transition-transform duration-200 hover:scale-105"
                  aria-label="Notifications"
                >
                  <Icon icon={Bell} size="sm" />
                </Button>
              </DropdownTrigger>
              <DropdownContent align="end" className="w-72">
                <DropdownLabel>Notifications</DropdownLabel>
                <DropdownSeparator />
                <div className="px-3 py-6 text-center text-sm text-muted-foreground">
                  You&apos;re all caught up.
                </div>
              </DropdownContent>
            </Dropdown>

            <Button
              variant="ghost"
              size="icon"
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="transition-transform duration-200 hover:scale-105"
            >
              <Icon icon={theme === "dark" ? Sun : Moon} size="sm" />
            </Button>

            <Dropdown>
              <DropdownTrigger asChild>
                <button
                  type="button"
                  className="flex h-10 w-10 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground shadow-[var(--shadow-sm)] transition-all duration-200 hover:scale-105 hover:shadow-[var(--shadow-md)]"
                  aria-label="Profile menu"
                >
                  {initials}
                </button>
              </DropdownTrigger>
              <DropdownContent align="end" className="w-56">
                {user && (
                  <>
                    <DropdownLabel>
                      <span className="block truncate font-medium">{user.full_name || "Account"}</span>
                      <span className="block truncate text-xs font-normal text-muted-foreground">
                        {user.email}
                      </span>
                    </DropdownLabel>
                    <DropdownSeparator />
                  </>
                )}
                <DropdownItem onSelect={() => navigate("/profile")}>
                  <Icon icon={UserCircle2} size="sm" className="mr-2 inline" />
                  Profile
                </DropdownItem>
                <DropdownItem onSelect={() => navigate("/settings")}>
                  <Icon icon={Settings} size="sm" className="mr-2 inline" />
                  Settings
                </DropdownItem>
                <DropdownSeparator />
                <DropdownItem destructive onSelect={() => void logout()}>
                  <Icon icon={LogOut} size="sm" className="mr-2 inline" />
                  Log out
                </DropdownItem>
              </DropdownContent>
            </Dropdown>
          </>
        }
      />

      <div className="border-b border-border/40 px-4 py-2 sm:hidden">
        <Breadcrumbs items={breadcrumbs} />
      </div>

      <GlobalSearchCommand open={commandOpen} onClose={closeCommand} />
    </>
  );
}
