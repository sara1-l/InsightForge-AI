import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import { Toaster } from "./components/feedback";
import { ConnectivitySync } from "./components/layout/ConnectivitySync";
import { MotionProvider } from "./design-system/motion";
import { AuthProvider } from "./features/auth/AuthProvider";
import { DeveloperModeProvider } from "./features/settings/DeveloperModeProvider";
import { ThemeProvider } from "./features/settings/ThemeProvider";
import "./index.css";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 30_000,
      gcTime: 5 * 60_000,
    },
  },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <DeveloperModeProvider>
          <MotionProvider>
            <AuthProvider>
              <ConnectivitySync />
              <App />
              <Toaster />
            </AuthProvider>
          </MotionProvider>
        </DeveloperModeProvider>
      </ThemeProvider>
    </QueryClientProvider>
  </StrictMode>
);
