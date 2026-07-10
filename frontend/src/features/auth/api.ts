import { apiClient } from "@/lib/api-client";
import type {
  LoginRequest,
  RegisterRequest,
  TokenResponse,
  User,
} from "@/types/auth";

export async function login(data: LoginRequest): Promise<TokenResponse> {
  const response = await apiClient.post<TokenResponse>("/api/v1/auth/login", data);
  return response.data;
}

export async function register(data: RegisterRequest): Promise<void> {
  await apiClient.post("/api/v1/auth/register", data);
}

export async function logout(): Promise<void> {
  await apiClient.post("/api/v1/auth/logout");
}

export async function getMe(): Promise<User> {
  const response = await apiClient.get<User>("/api/v1/auth/me");
  return response.data;
}
