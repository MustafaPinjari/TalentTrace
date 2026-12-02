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

export async function apiRequest<T>(
  path: string,
  options: RequestInit & { target?: ServiceTarget } = {},
): Promise<T> {
  const { target = "core", headers, ...init } = options;
  const baseUrl = getBaseUrl(target).replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;

  const response = await fetch(`${baseUrl}${normalizedPath}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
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
    throw new ApiClientError(
      payload?.detail ?? payload?.message ?? `Request failed (${response.status})`,
      response.status,
      payload,
    );
  }

  return (await response.json()) as T;
}
