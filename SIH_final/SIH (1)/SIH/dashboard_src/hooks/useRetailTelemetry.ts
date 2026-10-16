"use client";
// SIH 2026 — Edge Retail Intelligence Platform
// WebSocket hook with auto-reconnect and occupancy history buffer

import { useState, useEffect, useRef, useCallback } from "react";
import { RetailTelemetry, OccupancyDataPoint } from "../types/retail";

const MAX_HISTORY_POINTS = 60; // 60 seconds of 1 Hz telemetry

export function useRetailTelemetry(wsUrl = "ws://localhost:8000/ws/telemetry") {
  const [data, setData] = useState<RetailTelemetry | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [reconnectCount, setReconnectCount] = useState(0);
  const [history, setHistory] = useState<OccupancyDataPoint[]>([]);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<NodeJS.Timeout | null>(null);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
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
        setReconnectCount((c) => c + 1);
        // Exponential backoff: 2s, 4s, 8s ... max 16s
        const delay = Math.min(2000 * Math.pow(2, reconnectCount), 16000);
        console.log(`[SIH] WebSocket closed. Reconnecting in ${delay}ms...`);
        reconnectTimerRef.current = setTimeout(connect, delay);
      };

      ws.onerror = () => {
        ws.close();
      };
    } catch (err) {
      console.error("[SIH] Failed to create WebSocket:", err);
    }
  }, [wsUrl, reconnectCount]);

  useEffect(() => {
    connect();
    return () => {
      if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return { data, isConnected, history, reconnectCount };
}
