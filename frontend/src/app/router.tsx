import { createBrowserRouter, Navigate } from "react-router-dom";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { AppLayout } from "@/components/layout/AppLayout";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { LoginPage } from "@/features/auth/pages/LoginPage";
import { RegisterPage } from "@/features/auth/pages/RegisterPage";
import { ResearchDiscoveryPage } from "@/features/discovery/pages/ResearchDiscoveryPage";
import { DocumentDetailPage } from "@/features/documents/pages/DocumentDetailPage";
import { AIAnalyticsPage } from "@/features/analytics/pages/AIAnalyticsPage";
import { AIDebugConsolePage } from "@/features/debug/pages/AIDebugConsolePage";
import { ProjectDetailPage } from "@/features/projects/pages/ProjectDetailPage";
import { ProjectsPage } from "@/features/projects/pages/ProjectsPage";
import { ProjectInsightsPage } from "@/features/intelligence/pages/ProjectInsightsPage";
import { ResearchChatPage } from "@/features/chat/pages/ResearchChatPage";
import { AIExplainabilityPage } from "@/features/explainability/pages/AIExplainabilityPage";
import { SemanticSearchPage } from "@/features/search/pages/SemanticSearchPage";
import { RetrievalDebugPage } from "@/features/search/pages/RetrievalDebugPage";
import { BookmarksPage } from "@/features/workspace/pages/BookmarksPage";
import { ReportGeneratorPage } from "@/features/reports/pages/ReportGeneratorPage";
import { ResearchAgentPage } from "@/features/agent/pages/ResearchAgentPage";
import { GlobalSearchPage } from "@/features/workspace/pages/GlobalSearchPage";
import { SettingsPage } from "@/features/settings/pages/SettingsPage";
import { ProfilePage } from "@/features/profile/pages/ProfilePage";

function DiscoveryRoute() {
  return (
    <ErrorBoundary title="Research Discovery encountered an error">
      <ResearchDiscoveryPage />
    </ErrorBoundary>
  );
}

export const router = createBrowserRouter([
  {
    path: "/login",
    element: <LoginPage />,
  },
  {
    path: "/register",
    element: <RegisterPage />,
  },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { index: true, element: <ProjectsPage /> },
          { path: "discovery", element: <DiscoveryRoute /> },
          { path: "workspace/bookmarks", element: <BookmarksPage /> },
          { path: "workspace/search", element: <GlobalSearchPage /> },
          { path: "settings", element: <SettingsPage /> },
          { path: "profile", element: <ProfilePage /> },
          { path: "projects/:id", element: <ProjectDetailPage /> },
          { path: "projects/:id/discovery", element: <DiscoveryRoute /> },
          { path: "projects/:id/analytics", element: <AIAnalyticsPage /> },
          { path: "projects/:id/debug-console", element: <AIDebugConsolePage /> },
          { path: "projects/:id/insights", element: <ProjectInsightsPage /> },
          { path: "projects/:id/reports", element: <ReportGeneratorPage /> },
          { path: "projects/:id/agent", element: <ResearchAgentPage /> },
          { path: "projects/:id/chat", element: <ResearchChatPage /> },
          { path: "projects/:id/explainability", element: <AIExplainabilityPage /> },
          { path: "projects/:projectId/documents/:documentId/chat", element: <ResearchChatPage /> },
          { path: "projects/:id/search", element: <SemanticSearchPage /> },
          { path: "projects/:id/retrieval-debug", element: <RetrievalDebugPage /> },
          { path: "projects/:projectId/documents/:documentId", element: <DocumentDetailPage /> },
        ],
      },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
]);
