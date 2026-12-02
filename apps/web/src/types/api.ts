export interface ServiceHealth {
  status: string;
  service: string;
  timestamp?: string;
}

export interface ApiErrorPayload {
  detail?: string;
  message?: string;
  code?: string;
}
