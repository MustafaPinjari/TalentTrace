export type ServiceHealthStatus = "checking" | "online" | "degraded" | "offline";

export type ApiErrorCategory =
  | "offline"
  | "timeout"
  | "not_authenticated"
  | "session_expired"
  | "authentication_failed"
  | "access_denied"
  | "client_error"
  | "server_error";

export interface ServiceHealth {
  status?: string;
  service?: string;
  ready?: boolean;
  orchestrator_ready?: boolean;
  inference_mode?: string;
  container_runtime_available?: boolean;
  timestamp?: string;
}

export interface ApiErrorPayload {
  detail?: string;
  message?: string;
  code?: string;
  mfa_required?: boolean;
}
