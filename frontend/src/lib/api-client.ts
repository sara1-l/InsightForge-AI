import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import type { TokenResponse } from "@/types/auth";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

let accessToken: string | null = null;
let refreshPromise: Promise<string | null> | null = null;
const authFailureListeners = new Set<() => void>();

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function getAccessToken() {
  return accessToken;
}

export function onAuthFailure(listener: () => void) {
  authFailureListeners.add(listener);
  return () => {
    authFailureListeners.delete(listener);
  };
}

function notifyAuthFailure() {
  for (const listener of authFailureListeners) {
    listener();
  }
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  // Let the browser set multipart boundary — do not force application/json or bare multipart
  if (config.data instanceof FormData) {
    delete config.headers["Content-Type"];
  }
  return config;
});

async function refreshAccessToken(): Promise<string | null> {
  try {
    const { data } = await axios.post<TokenResponse>(
      `${API_BASE_URL}/api/v1/auth/refresh`,
      {},
      { withCredentials: true }
    );
    accessToken = data.access_token;
    return accessToken;
  } catch {
    accessToken = null;
    notifyAuthFailure();
    return null;
  }
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & {
      _retry?: boolean;
    };

    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !originalRequest.url?.includes("/auth/login") &&
      !originalRequest.url?.includes("/auth/register") &&
      !originalRequest.url?.includes("/auth/refresh")
    ) {
      originalRequest._retry = true;

      if (!refreshPromise) {
        refreshPromise = refreshAccessToken().finally(() => {
          refreshPromise = null;
        });
      }

      const newToken = await refreshPromise;
      if (newToken) {
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        return apiClient(originalRequest);
      }
    }

    return Promise.reject(error);
  }
);

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status;
    const data = error.response?.data as { detail?: unknown } | undefined;
    const detail = data?.detail;

    if (typeof detail === "string") {
      return status ? `[${status}] ${detail}` : detail;
    }
    if (Array.isArray(detail)) {
      const message = detail.map((item) => item.msg ?? String(item)).join(", ");
      return status ? `[${status}] ${message}` : message;
    }

    if (error.response) {
      return `[${status}] ${error.response.statusText || "Request failed"}`;
    }

    if (error.code === "ERR_NETWORK" || error.message === "Network Error") {
      return (
        "Unable to reach the API. Check that the backend is running and that " +
        "VITE_API_BASE_URL is correct (use an empty value in dev to route through the Vite proxy). " +
        "If the backend returned a server error, run: alembic upgrade head"
      );
    }

    return error.message;
  }
  if (error instanceof Error) return error.message;
  return "An unexpected error occurred";
}
