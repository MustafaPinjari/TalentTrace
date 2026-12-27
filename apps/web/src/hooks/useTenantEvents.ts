"use client";

import { useEffect, useState } from "react";

import { env } from "@/config/env";

export interface LiveEventItem {
  id: string;
  category: string;
  title: string;
  body: string;
  is_read: boolean;
  created_at: string;
}

export function useTenantEvents(instId: string | undefined) {
  const [events, setEvents] = useState<LiveEventItem[]>([]);
  const [transport, setTransport] = useState<"sse" | "polling" | "idle">("idle");

  useEffect(() => {
    if (!instId) return;
    let closed = false;
    let pollTimer: ReturnType<typeof setInterval> | null = null;
    let es: EventSource | null = null;

    const startPolling = () => {
      if (closed || pollTimer) return;
      setTransport("polling");
      const fetchPoll = async () => {
        try {
          const res = await fetch(
            `${env.coreApiUrl}/tenants/institutions/${instId}/events/stream/?mode=poll`,
            { credentials: "include" },
          );
          if (res.ok && !closed) {
            const data = (await res.json()) as { events?: LiveEventItem[] };
            if (Array.isArray(data.events)) {
              setEvents(data.events);
            }
          }
        } catch {
          // Non-fatal fallback retry
        }
      };
      void fetchPoll();
      pollTimer = setInterval(() => void fetchPoll(), 30000);
    };

    try {
      es = new EventSource(
        `${env.coreApiUrl}/tenants/institutions/${instId}/events/stream/`,
        { withCredentials: true },
      );
      es.addEventListener("snapshot", (ev) => {
        if (closed) return;
        setTransport("sse");
        try {
          const parsed = JSON.parse((ev as MessageEvent).data) as { events?: LiveEventItem[] };
          if (Array.isArray(parsed.events)) setEvents(parsed.events);
        } catch {
          // ignore parse noise
        }
      });
      es.onerror = () => {
        es?.close();
        es = null;
        startPolling();
      };
    } catch {
      startPolling();
    }

    return () => {
      closed = true;
      es?.close();
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [instId]);

  return { events, transport };
}
