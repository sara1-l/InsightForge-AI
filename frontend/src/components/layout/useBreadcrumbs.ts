import { useMemo } from "react";
import { useLocation, useParams } from "react-router-dom";
import { useProject } from "@/features/projects/hooks";

export interface BreadcrumbItem {
  label: string;
  to?: string;
}

const SEGMENT_LABELS: Record<string, string> = {
  discovery: "Discovery",
  insights: "Insights",
  reports: "Reports",
  agent: "AI Agent",
  chat: "Research Chat",
  search: "Search",
  "retrieval-debug": "Retrieval Debug",
  documents: "Documents",
  workspace: "Workspace",
  bookmarks: "Bookmarks",
  settings: "Settings",
  profile: "Profile",
  projects: "Projects",
};

function formatLabel(segment: string, documentId?: string) {
  if (documentId && segment === documentId) return "Document";
  const mapped = SEGMENT_LABELS[segment];
  if (mapped) return mapped;
  return segment.replace(/-/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

export function useBreadcrumbs(): BreadcrumbItem[] {
  const location = useLocation();
  const params = useParams();
  const projectId = params.id ?? params.projectId;
  const { data: project } = useProject(projectId ?? "");

  return useMemo(() => {
    const pathname = location.pathname;

    if (pathname === "/") {
      return [{ label: "Dashboard" }];
    }

    const crumbs: BreadcrumbItem[] = [{ label: "Dashboard", to: "/" }];

    if (pathname.startsWith("/projects/") && projectId) {
      crumbs.push({
        label: project?.name ?? "Project",
        to: `/projects/${projectId}`,
      });

      const tail = pathname.replace(`/projects/${projectId}`, "").split("/").filter(Boolean);
      let path = `/projects/${projectId}`;

      tail.forEach((segment, index) => {
        path += `/${segment}`;
        const isLast = index === tail.length - 1;
        crumbs.push({
          label: formatLabel(segment, params.documentId),
          to: isLast ? undefined : path,
        });
      });

      return crumbs;
    }

    const parts = pathname.split("/").filter(Boolean);
    let path = "";

    parts.forEach((segment, index) => {
      path += `/${segment}`;
      const isLast = index === parts.length - 1;
      crumbs.push({
        label: formatLabel(segment),
        to: isLast ? undefined : path,
      });
    });

    return crumbs;
  }, [location.pathname, project?.name, projectId, params.documentId]);
}
