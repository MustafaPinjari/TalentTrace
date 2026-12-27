import { env } from "@/config/env";
import type { ApiErrorPayload } from "@/types/api";

export type ServiceTarget = "core" | "agent";

export class ApiClientError extends Error {
  readonly status: number;
  readonly payload?: ApiErrorPayload;

  constructor(message: string, status: number, payload?: ApiErrorPayload) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.payload = payload;
  }
}

function getBaseUrl(target: ServiceTarget): string {
  return target === "core" ? env.coreApiUrl : env.agentApiUrl;
}

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const parts = document.cookie.split(";").map((c) => c.trim());
  for (const part of parts) {
    if (part.startsWith(`${name}=`)) {
      return decodeURIComponent(part.slice(name.length + 1));
    }
  }
  return null;
}

async function ensureCsrfToken(): Promise<string | null> {
  let token = getCookie("csrftoken");
  if (!token) {
    await fetch(`${env.coreApiUrl}/accounts/csrf/`, {
      method: "GET",
      credentials: "include",
    });
    token = getCookie("csrftoken");
  }
  return token;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit & { target?: ServiceTarget } = {},
): Promise<T> {
  const { target = "core", headers, method = "GET", ...init } = options;
  const baseUrl = getBaseUrl(target).replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const isFormData = typeof FormData !== "undefined" && init.body instanceof FormData;

  const extraHeaders: Record<string, string> = {};
  if (!isFormData) {
    extraHeaders["Content-Type"] = "application/json";
  }
  if (target === "core" && !["GET", "HEAD", "OPTIONS"].includes(method.toUpperCase())) {
    const csrf = await ensureCsrfToken();
    if (csrf) {
      extraHeaders["X-CSRFToken"] = csrf;
    }
  }

  const response = await fetch(`${baseUrl}${normalizedPath}`, {
    ...init,
    method,
    credentials: "include",
    headers: {
      ...extraHeaders,
      ...headers,
    },
  });

  if (!response.ok) {
    let payload: ApiErrorPayload | undefined;
    try {
      payload = (await response.json()) as ApiErrorPayload;
    } catch {
      payload = undefined;
    }
    const fallbackMessage =
      response.status >= 500
        ? target === "core"
          ? "Core API server is unreachable on http://127.0.0.1:8000. Start scripts\\run-core-api.bat (or scripts\\start-demo.bat) and verify PostgreSQL / SQLite is running."
          : "Agent API server is unreachable on http://127.0.0.1:8001. Start scripts\\run-agent-api.bat."
        : `Request failed (${response.status})`;
    throw new ApiClientError(
      payload?.detail ?? payload?.message ?? fallbackMessage,
      response.status,
      payload,
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

export async function apiDownload(
  path: string,
  fallbackFilename = "attachment",
  target: ServiceTarget = "core",
): Promise<void> {
  const baseUrl = getBaseUrl(target).replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;

  const response = await fetch(`${baseUrl}${normalizedPath}`, {
    method: "GET",
    credentials: "include",
  });

  if (!response.ok) {
    let payload: ApiErrorPayload | undefined;
    try {
      payload = (await response.json()) as ApiErrorPayload;
    } catch {
      payload = undefined;
    }
    throw new ApiClientError(
      payload?.detail ?? payload?.message ?? `Download failed (${response.status})`,
      response.status,
      payload,
    );
  }

  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = disposition.match(/filename\*?=(?:UTF-8''|")?([^";]+)/i);
  const resolvedName = match ? decodeURIComponent(match[1].replace(/"/g, "").trim()) : fallbackFilename;

  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = resolvedName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
}
