import { apiClient } from "@/lib/api-client";
import type {
  AuthResponse,
  CreateProjectPayload,
  Project,
  ProjectDetail,
  ProjectListResponse,
  RenderJob,
  Voice,
} from "@/types";

// ---- Auth ----
export async function registerUser(payload: {
  email: string;
  password: string;
  full_name?: string;
}): Promise<AuthResponse> {
  const { data } = await apiClient.post<AuthResponse>("/auth/register", payload);
  return data;
}

export async function loginUser(payload: {
  email: string;
  password: string;
}): Promise<AuthResponse> {
  const { data } = await apiClient.post<AuthResponse>("/auth/login", payload);
  return data;
}

// ---- Projects ----
export async function createProject(payload: CreateProjectPayload): Promise<Project> {
  const { data } = await apiClient.post<Project>("/projects", payload);
  return data;
}

export async function generateVideo(projectId: string): Promise<RenderJob> {
  const { data } = await apiClient.post<RenderJob>(`/projects/${projectId}/generate`);
  return data;
}

export async function listProjects(page = 1, pageSize = 20): Promise<ProjectListResponse> {
  const { data } = await apiClient.get<ProjectListResponse>("/projects", {
    params: { page, page_size: pageSize },
  });
  return data;
}

export async function getProject(projectId: string): Promise<ProjectDetail> {
  const { data } = await apiClient.get<ProjectDetail>(`/projects/${projectId}`);
  return data;
}

export async function getRenderStatus(projectId: string): Promise<RenderJob> {
  const { data } = await apiClient.get<RenderJob>(`/projects/${projectId}/render-status`);
  return data;
}

export async function deleteProject(projectId: string): Promise<void> {
  await apiClient.delete(`/projects/${projectId}`);
}

// ---- Voices ----
export async function listVoices(languageCode?: string): Promise<Voice[]> {
  const { data } = await apiClient.get<Voice[]>("/voices", {
    params: languageCode ? { language_code: languageCode } : {},
  });
  return data;
}
