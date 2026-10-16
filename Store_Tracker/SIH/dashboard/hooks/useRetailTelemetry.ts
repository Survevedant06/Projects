"use client";
// SIH 2026 — Edge Retail Intelligence Platform
// WebSocket hook with auto-reconnect, occupancy history buffer, and instant HTTP fallback

import { useState, useEffect, useRef, useCallback } from "react";
import { RetailTelemetry, OccupancyDataPoint } from "../types/retail";
import { getWsUrl, getApiBaseUrl } from "../lib/config";

const MAX_HISTORY_POINTS = 60; // 60 seconds of 1 Hz telemetry

export function useRetailTelemetry(wsUrl?: string) {
  const effectiveWsUrl = wsUrl || getWsUrl();
  const [data, setData] = useState<RetailTelemetry | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [reconnectCount, setReconnectCount] = useState(0);
  const [history, setHistory] = useState<OccupancyDataPoint[]>([]);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<NodeJS.Timeout | null>(null);
  const pollTimerRef = useRef<NodeJS.Timeout | null>(null);
  const reconnectCountRef = useRef(0);
  const isWsConnectedRef = useRef(false);

  const processIncomingTelemetry = useCallback((parsed: RetailTelemetry) => {
    setData(parsed);
    setHistory((prev) => {
      const now = new Date();
      const label = `${now.getMinutes().toString().padStart(2, "0")}:${now
        .getSeconds()
        .toString()
        .padStart(2, "0")}`;
      const point: OccupancyDataPoint = {
        time: label,
        occupancy: parsed.total_store_occupancy ?? 0,
        queue: parsed.queue_count ?? 0,
      };
      const updated = [...prev, point];
      return updated.length > MAX_HISTORY_POINTS
        ? updated.slice(updated.length - MAX_HISTORY_POINTS)
        : updated;
    });
  }, []);

  // Instant HTTP rehydration & fallback polling
  const fetchHttpTelemetry = useCallback(async () => {
    try {
      const baseUrl = getApiBaseUrl();
      const res = await fetch(`${baseUrl}/api/dashboard`, { cache: "no-store" });
      if (res.ok) {
        const json = await res.json();
        processIncomingTelemetry(json);
        if (!isWsConnectedRef.current) {
          setIsConnected(true);
        }
      }
    } catch {
      // Edge server may be booting up; silence transient network fetch error
    }
  }, [processIncomingTelemetry]);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(effectiveWsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        isWsConnectedRef.current = true;
        setIsConnected(true);
        reconnectCountRef.current = 0;
        setReconnectCount(0);
        console.log("[SIH] WebSocket connected to edge node.");
      };

      ws.onmessage = (event) => {
        try {
          const parsed: RetailTelemetry = JSON.parse(event.data);
          processIncomingTelemetry(parsed);
        } catch (err) {
          console.error("[SIH] Error parsing telemetry JSON:", err);
        }
      };

      ws.onclose = () => {
        isWsConnectedRef.current = false;
        const currentCount = reconnectCountRef.current;
        reconnectCountRef.current = currentCount + 1;
        setReconnectCount(currentCount + 1);

        const delay = Math.min(2000 * Math.pow(2, currentCount), 16000);
        console.log(`[SIH] WebSocket closed. Reconnecting in ${delay}ms (attempt ${currentCount + 1})...`);
        reconnectTimerRef.current = setTimeout(connect, delay);
      };

      ws.onerror = () => {
        ws.close();
      };
    } catch (err) {
      console.error("[SIH] Failed to create WebSocket:", err);
    }
  }, [effectiveWsUrl, processIncomingTelemetry]);

  useEffect(() => {
    // 1. Instantly fetch initial state over HTTP
    fetchHttpTelemetry();

    // 2. Connect WebSocket
    connect();

    // 3. Fallback interval: If WS is down, poll HTTP every 2 seconds
    pollTimerRef.current = setInterval(() => {
      if (!isWsConnectedRef.current) {
        fetchHttpTelemetry();
      }
    }, 2000);

    return () => {
      if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, [connect, fetchHttpTelemetry]);

  return { data, isConnected, history, reconnectCount };
}
