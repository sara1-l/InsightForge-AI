import type { ResearchProject, ResearchProjectList } from "@/types/project";

/**
 * GET /api/v1/projects returns a paginated envelope:
 *   { items: ResearchProject[], total: number }
 *
 * Some UI code incorrectly assumed the root value was ResearchProject[].
 */
export function normalizeProjectListResponse(data: unknown): ResearchProject[] {
  if (data == null) {
    return [];
  }

  if (Array.isArray(data)) {
    if (import.meta.env.DEV) {
      console.warn(
        "[projects] Received a bare array from the projects API. Expected { items, total }.",
        data
      );
    }
    return data as ResearchProject[];
  }

  if (typeof data === "object" && "items" in data) {
    const items = (data as ResearchProjectList).items;
    if (Array.isArray(items)) {
      return items;
    }
    if (import.meta.env.DEV) {
      console.warn("[projects] Paginated response has non-array items:", data);
    }
    return [];
  }

  if (import.meta.env.DEV) {
    console.warn("[projects] Unexpected projects list response shape:", data);
  }
  return [];
}

export function getProjectListTotal(data: unknown, items: ResearchProject[]): number {
  if (data != null && typeof data === "object" && "total" in data) {
    const total = (data as ResearchProjectList).total;
    if (typeof total === "number" && Number.isFinite(total)) {
      return total;
    }
  }
  return items.length;
}
