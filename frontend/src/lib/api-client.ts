/**
 * AeroTwin AI — API Client
 *
 * Centralized HTTP client using Axios with built-in authentication,
 * error handling, and request/response interceptors.
 */

import axios, { AxiosError, type InternalAxiosRequestConfig } from "axios";
import { toast } from "sonner";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

/**
 * Demo mode bypasses real authentication. When enabled, API 401s must not
 * trigger token refresh or redirect to /login — demo sessions are local.
 */
export const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === "true";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = getAccessToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error),
);

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };

    if (error.response?.status === 401 && !originalRequest._retry && !DEMO_MODE) {
      originalRequest._retry = true;
      try {
        const newToken = await refreshAccessToken();
        if (newToken) {
          originalRequest.headers.Authorization = `Bearer ${newToken}`;
          return apiClient(originalRequest);
        }
      } catch {
        clearTokens();
        window.location.href = "/login";
      }
    }

    const message = extractErrorMessage(error);
    if (error.response?.status && error.response.status >= 400 && !DEMO_MODE) {
      toast.error(message);
    }

    return Promise.reject(error);
  },
);

function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return sessionStorage.getItem("access_token");
}

function setAccessToken(token: string): void {
  if (typeof window === "undefined") return;
  sessionStorage.setItem("access_token", token);
}

function clearTokens(): void {
  if (typeof window === "undefined") return;
  sessionStorage.removeItem("access_token");
  document.cookie = "refresh_token=; Max-Age=0; path=/;";
}

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = document.cookie
    .split("; ")
    .find((row) => row.startsWith("refresh_token="))
    ?.split("=")[1];

  if (!refreshToken) return null;

  const response = await axios.post(`${API_BASE_URL}/auth/refresh`, {
    refresh_token: refreshToken,
  });

  const { access_token } = response.data;
  setAccessToken(access_token);
  return access_token;
}

function extractErrorMessage(error: AxiosError): string {
  if (error.response?.data && typeof error.response.data === "object") {
    const data = error.response.data as Record<string, unknown>;
    if (typeof data.message === "string") return data.message;
    if (typeof data.detail === "string") return data.detail;
  }
  if (error.message === "Network Error") {
    return "Unable to connect to the server. Please check your connection.";
  }
  return "An unexpected error occurred. Please try again.";
}

export { setAccessToken, clearTokens };
