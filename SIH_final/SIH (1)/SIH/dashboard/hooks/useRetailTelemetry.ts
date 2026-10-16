"use client";
// SIH 2026 — Edge Retail Intelligence Platform
// WebSocket hook with auto-reconnect and occupancy history buffer

import { useState, useEffect, useRef, useCallback } from "react";
import { RetailTelemetry, OccupancyDataPoint } from "../types/retail";
import { getWsUrl } from "../lib/config";

const MAX_HISTORY_POINTS = 60; // 60 seconds of 1 Hz telemetry

export function useRetailTelemetry(wsUrl?: string) {
  const effectiveWsUrl = wsUrl || getWsUrl();
  const [data, setData] = useState<RetailTelemetry | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [reconnectCount, setReconnectCount] = useState(0);
  const [history, setHistory] = useState<OccupancyDataPoint[]>([]);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<NodeJS.Timeout | null>(null);
  // useRef so the onclose callback always reads the current value (fixes stale closure bug)
  const reconnectCountRef = useRef(0);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(effectiveWsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        reconnectCountRef.current = 0;
        setReconnectCount(0);
        console.log("[SIH] WebSocket connected to edge node.");
      };

      ws.onmessage = (event) => {
        try {
          const parsed: RetailTelemetry = JSON.parse(event.data);
          setData(parsed);

          // Append to rolling history buffer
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
        } catch (err) {
          console.error("[SIH] Error parsing telemetry JSON:", err);
        }
      };

      ws.onclose = () => {
        setIsConnected(false);
        // Use ref for current count — never stale inside this closure
        const currentCount = reconnectCountRef.current;
        reconnectCountRef.current = currentCount + 1;
        setReconnectCount(currentCount + 1);
        // Exponential backoff: 2s, 4s, 8s ... max 16s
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
  }, [wsUrl]); // removed reconnectCount from deps — using ref instead

  useEffect(() => {
    connect();
    return () => {
      if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return { data, isConnected, history, reconnectCount };
}
