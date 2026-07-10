import { apiClient } from "@/lib/api-client";
import type {
  ResearchProject,
  ResearchProjectCreate,
  ResearchProjectList,
  ResearchProjectUpdate,
} from "@/types/project";

export async function listProjects(): Promise<ResearchProjectList> {
  const response = await apiClient.get<ResearchProjectList>("/api/v1/projects");
  return response.data;
}

export async function getProject(id: string): Promise<ResearchProject> {
  const response = await apiClient.get<ResearchProject>(`/api/v1/projects/${id}`);
  return response.data;
}

export async function createProject(data: ResearchProjectCreate): Promise<ResearchProject> {
  const response = await apiClient.post<ResearchProject>("/api/v1/projects", data);
  return response.data;
}

export async function updateProject(
  id: string,
  data: ResearchProjectUpdate
): Promise<ResearchProject> {
  const response = await apiClient.patch<ResearchProject>(`/api/v1/projects/${id}`, data);
  return response.data;
}

export async function deleteProject(id: string): Promise<void> {
  await apiClient.delete(`/api/v1/projects/${id}`);
}
