import { Outlet, useLocation } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { PageTransition } from "@/design-system/motion";
import { slideFromLeft, reducedTransition, reducedVariants } from "@/design-system/motion/presets";
import { useReducedMotion } from "@/design-system/motion/useReducedMotion";
import { AppSidebar } from "./AppSidebar";
import { AppTopbar } from "./AppTopbar";
import { LayoutProvider, useLayout } from "./LayoutProvider";
import { MainContent } from "./MainContent";
import { ProjectContextPanel } from "./ProjectContextPanel";

function AppLayoutShell() {
  const location = useLocation();
  const reduced = useReducedMotion();
  const { mobileSidebarOpen, setMobileSidebarOpen, rightPanel, sidebarCollapsed } = useLayout();

  const showProjectPanel = /^\/projects\/[^/]+/.test(location.pathname);
  const mobileSidebarVariants = reducedVariants(reduced, slideFromLeft);

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      {/* Desktop sidebar */}
      <div className="hidden shrink-0 md:block">
        <AppSidebar collapsed={sidebarCollapsed} className="h-screen" />
      </div>

      {/* Mobile sidebar overlay */}
      <AnimatePresence>
        {mobileSidebarOpen && (
          <>
            <motion.button
              type="button"
              aria-label="Close navigation"
              className="fixed inset-0 z-40 bg-primary/50 backdrop-blur-sm md:hidden"
              onClick={() => setMobileSidebarOpen(false)}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={reducedTransition(reduced, { duration: 0.2 })}
            />
            <motion.div
              className="fixed inset-y-0 left-0 z-50 md:hidden"
              variants={mobileSidebarVariants}
              initial="initial"
              animate="animate"
              exit="exit"
              transition={reducedTransition(reduced)}
            >
              <AppSidebar collapsed={false} showCollapseToggle={false} className="h-screen shadow-[var(--shadow-lg)]" />
            </motion.div>
          </>
        )}
      </AnimatePresence>

      {/* Main column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <AppTopbar />

        <div className="flex min-h-0 flex-1">
          <main className="min-w-0 flex-1 overflow-y-auto overscroll-y-contain">
            <MainContent>
              <PageTransition>
                <Outlet />
              </PageTransition>
            </MainContent>
          </main>

          {rightPanel}
          {showProjectPanel && <ProjectContextPanel />}
        </div>
      </div>
    </div>
  );
}

export function AppLayout() {
  return (
    <LayoutProvider>
      <AppLayoutShell />
    </LayoutProvider>
  );
}
