import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";

interface LayoutContextValue {
  mobileSidebarOpen: boolean;
  setMobileSidebarOpen: (open: boolean) => void;
  toggleMobileSidebar: () => void;
  sidebarCollapsed: boolean;
  setSidebarCollapsed: (collapsed: boolean) => void;
  toggleSidebarCollapsed: () => void;
  projectPanelCollapsed: boolean;
  setProjectPanelCollapsed: (collapsed: boolean) => void;
  toggleProjectPanelCollapsed: () => void;
  rightPanel: ReactNode | null;
  setRightPanel: (panel: ReactNode | null) => void;
}

const LayoutContext = createContext<LayoutContextValue | null>(null);

const SIDEBAR_COLLAPSED_KEY = "insightforge-sidebar-collapsed";
const PROJECT_PANEL_COLLAPSED_KEY = "insightforge-project-panel-collapsed";

export function LayoutProvider({ children }: { children: ReactNode }) {
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => {
    if (typeof window === "undefined") return false;
    return window.localStorage.getItem(SIDEBAR_COLLAPSED_KEY) === "true";
  });
  const [projectPanelCollapsed, setProjectPanelCollapsed] = useState(() => {
    if (typeof window === "undefined") return false;
    return window.localStorage.getItem(PROJECT_PANEL_COLLAPSED_KEY) === "true";
  });
  const [rightPanel, setRightPanel] = useState<ReactNode | null>(null);

  const toggleMobileSidebar = useCallback(() => {
    setMobileSidebarOpen((open) => !open);
  }, []);

  const toggleSidebarCollapsed = useCallback(() => {
    setSidebarCollapsed((collapsed) => {
      const next = !collapsed;
      window.localStorage.setItem(SIDEBAR_COLLAPSED_KEY, String(next));
      return next;
    });
  }, []);

  const toggleProjectPanelCollapsed = useCallback(() => {
    setProjectPanelCollapsed((collapsed) => {
      const next = !collapsed;
      window.localStorage.setItem(PROJECT_PANEL_COLLAPSED_KEY, String(next));
      return next;
    });
  }, []);

  const value = useMemo(
    () => ({
      mobileSidebarOpen,
      setMobileSidebarOpen,
      toggleMobileSidebar,
      sidebarCollapsed,
      setSidebarCollapsed,
      toggleSidebarCollapsed,
      projectPanelCollapsed,
      setProjectPanelCollapsed,
      toggleProjectPanelCollapsed,
      rightPanel,
      setRightPanel,
    }),
    [
      mobileSidebarOpen,
      toggleMobileSidebar,
      sidebarCollapsed,
      toggleSidebarCollapsed,
      projectPanelCollapsed,
      toggleProjectPanelCollapsed,
      rightPanel,
    ]
  );

  return <LayoutContext.Provider value={value}>{children}</LayoutContext.Provider>;
}

export function useLayout() {
  const context = useContext(LayoutContext);
  if (!context) {
    throw new Error("useLayout must be used within LayoutProvider");
  }
  return context;
}
