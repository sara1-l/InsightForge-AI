export type ProjectStatus = "active" | "archived";

export interface ResearchProject {
  id: string;
  user_id: string;
  name: string;
  description: string | null;
  status: ProjectStatus;
  created_at: string;
  updated_at: string;
}

export interface ResearchProjectList {
  items: ResearchProject[];
  total: number;
}

export interface ResearchProjectCreate {
  name: string;
  description?: string;
}

export interface ResearchProjectUpdate {
  name?: string;
  description?: string;
  status?: ProjectStatus;
}
