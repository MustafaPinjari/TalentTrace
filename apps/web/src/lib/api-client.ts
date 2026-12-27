import { env } from "@/config/env";
import type { ApiErrorCategory, ApiErrorPayload } from "@/types/api";

export type ServiceTarget = "core" | "agent" | "runner";

const SESSION_ACTIVE_KEY = "talenttrace.sessionActive";

export function getActiveSessionHint(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.sessionStorage.getItem(SESSION_ACTIVE_KEY) === "1";
  } catch {
    return false;
  }
}

export function setActiveSessionHint(active: boolean): void {
  if (typeof window === "undefined") return;
  try {
    if (active) {
      window.sessionStorage.setItem(SESSION_ACTIVE_KEY, "1");
    } else {
      window.sessionStorage.removeItem(SESSION_ACTIVE_KEY);
    }
  } catch {
    /* ignore storage failures */
  }
}

export class ApiClientError extends Error {
  readonly status: number;
  readonly category: ApiErrorCategory;
  readonly statusLabel: string;
  readonly payload?: ApiErrorPayload;

  constructor(
    message: string,
    status: number,
    payload?: ApiErrorPayload,
    category: ApiErrorCategory = "client_error",
    statusLabel = "ERROR",
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.category = category;
    this.statusLabel = statusLabel;
    this.payload = payload;
  }
}

export function classifyHttpFailure(params: {
  path: string;
  status: number;
  payload?: ApiErrorPayload;
  isJsonResponse: boolean;
  hadActiveSession: boolean;
  target: ServiceTarget;
}): { category: ApiErrorCategory; statusLabel: string; message: string } {
  const { path, status, payload, isJsonResponse, hadActiveSession, target } = params;
  const serverDetail = payload?.detail ?? payload?.message ?? "";
  const isLoginEndpoint = path.includes("/accounts/login");
  const isMeEndpoint = path.includes("/accounts/me");

  // Proxy/gateway unavailability or non-JSON 5xx returned by Next.js rewrite when upstream refuses connection
  if (status === 502 || status === 503 || status === 504 || (status >= 500 && !isJsonResponse)) {
    const svcName =
      target === "core" ? "Core API" : target === "agent" ? "Agent API" : "Assessment Runner";
    return {
      category: "offline",
      statusLabel: "OFFLINE",
      message:
        serverDetail ||
        `${svcName} is unreachable. Verify start-talenttrace.bat and backend processes are running.`,
    };
  }

  if (status === 401) {
    if (isLoginEndpoint) {
      return {
        category: "authentication_failed",
        statusLabel: "AUTHENTICATION FAILED",
        message: serverDetail || "Invalid email or password.",
      };
    }
    if (isMeEndpoint && !hadActiveSession) {
      return {
        category: "not_authenticated",
        statusLabel: "NOT AUTHENTICATED",
        message: serverDetail || "Not authenticated.",
      };
    }
    return {
      category: "session_expired",
      statusLabel: "SESSION EXPIRED",
      message: serverDetail || "Your session has expired. Please sign in again.",
    };
  }

  if (status === 403) {
    const looksUnauthenticatedMe =
      isMeEndpoint &&
      (/credentials were not provided/i.test(serverDetail) || !hadActiveSession);
    if (looksUnauthenticatedMe) {
      return {
        category: hadActiveSession ? "session_expired" : "not_authenticated",
        statusLabel: hadActiveSession ? "SESSION EXPIRED" : "NOT AUTHENTICATED",
        message: serverDetail || "Not authenticated.",
      };
    }
    return {
      category: "access_denied",
      statusLabel: "ACCESS DENIED",
      message: serverDetail || "Access denied by server RBAC policy.",
    };
  }

  if (status >= 500) {
    return {
      category: "server_error",
      statusLabel: "SERVER ERROR",
      message: serverDetail || `Server returned HTTP ${status}.`,
    };
  }

  return {
    category: "client_error",
    statusLabel: `HTTP ${status}`,
    message: serverDetail || `Request failed (${status})`,
  };
}

function getBaseUrl(target: ServiceTarget): string {
  if (target === "core") return env.coreApiUrl;
  if (target === "agent") return env.agentApiUrl;
  return env.runnerApiUrl;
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
  options: RequestInit & { target?: ServiceTarget; timeoutMs?: number } = {},
): Promise<T> {
  const {
    target = "core",
    timeoutMs = 15_000,
    headers,
    method = "GET",
    signal,
    ...init
  } = options;
  const baseUrl = getBaseUrl(target).replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const isFormData = typeof FormData !== "undefined" && init.body instanceof FormData;

  const extraHeaders: Record<string, string> = {};
  if (!isFormData) {
    extraHeaders["Content-Type"] = "application/json";
  }

  const controller = new AbortController();
  const timeoutId =
    typeof window !== "undefined" && timeoutMs > 0
      ? window.setTimeout(() => controller.abort(), timeoutMs)
      : undefined;
  const abortOnCaller = () => controller.abort();
  if (signal) {
    if (signal.aborted) controller.abort();
    else signal.addEventListener("abort", abortOnCaller, { once: true });
  }

  try {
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
      signal: controller.signal,
      headers: {
        ...extraHeaders,
        ...headers,
      },
    });

    if (!response.ok) {
      let payload: ApiErrorPayload | undefined;
      let isJson = false;
      const contentType = response.headers.get("content-type") ?? "";
      if (contentType.includes("application/json")) {
        try {
          payload = (await response.json()) as ApiErrorPayload;
          isJson = Boolean(payload && typeof payload === "object");
        } catch {
          payload = undefined;
        }
      } else {
        const raw = await response.text().catch(() => "");
        if (raw.trim().startsWith("{")) {
          try {
            payload = JSON.parse(raw) as ApiErrorPayload;
            isJson = true;
          } catch {
            payload = undefined;
          }
        }
      }

      const classified = classifyHttpFailure({
        path: normalizedPath,
        status: response.status,
        payload,
        isJsonResponse: isJson,
        hadActiveSession: getActiveSessionHint(),
        target,
      });

      if (classified.category === "session_expired" || classified.category === "not_authenticated") {
        setActiveSessionHint(false);
      }

      throw new ApiClientError(
        classified.message,
        response.status,
        payload,
        classified.category,
        classified.statusLabel,
      );
    }

    if (response.status === 204) {
      return undefined as T;
    }

    const text = await response.text();
    const parsed = (text ? JSON.parse(text) : undefined) as T;
    if (
      target === "core" &&
      (normalizedPath.startsWith("/accounts/login") || normalizedPath.startsWith("/accounts/me"))
    ) {
      setActiveSessionHint(true);
    }
    return parsed;
  } catch (err) {
    if (err instanceof ApiClientError) {
      throw err;
    }
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiClientError(
        "Request timed out while waiting for backend service.",
        0,
        undefined,
        "timeout",
        "TIMEOUT",
      );
    }
    const svcName =
      target === "core" ? "Core API" : target === "agent" ? "Agent API" : "Assessment Runner";
    throw new ApiClientError(
      `${svcName} connection failed or refused.`,
      0,
      undefined,
      "offline",
      "OFFLINE",
    );
  } finally {
    if (timeoutId !== undefined) window.clearTimeout(timeoutId);
    if (signal) signal.removeEventListener("abort", abortOnCaller);
  }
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
      response.status === 403 ? "access_denied" : "client_error",
      response.status === 403 ? "ACCESS DENIED" : `HTTP ${response.status}`,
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
