# Frontend Integration Guide (React / Next.js + Tailwind CSS)

This guide shows how to connect your Next.js application to the SIH on-device retail intelligence WebSocket server.

---

## 1. TypeScript Types (`types/retail.ts`)

```typescript
export interface QueueMember {
  track_id: number;
  wait_time_sec: number;
}

export interface ShelfStatus {
  shelf_id: string;
  shelf_name: string;
  item_count: number;
  min_threshold: number;
  status: "NORMAL" | "LOW_STOCK" | "OUT_OF_STOCK";
}

export interface RetailTelemetry {
  event: string;
  timestamp: number;
  total_store_occupancy: number;
  queue_count: number;
  max_wait_time_sec: number;
  active_queue_details: QueueMember[];
  shelves: ShelfStatus[];
}
```

---

## 2. Reusable WebSocket Hook (`hooks/useRetailTelemetry.ts`)

Handles auto-reconnect, connection state, and receiving real-time JSON frames:

```typescript
import { useState, useEffect, useRef } from "react";
import { RetailTelemetry } from "../types/retail";

export function useRetailTelemetry(wsUrl = "ws://localhost:8000/ws/telemetry") {
  const [data, setData] = useState<RetailTelemetry | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let reconnectTimer: NodeJS.Timeout;

    function connect() {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const parsed: RetailTelemetry = JSON.parse(event.data);
          setData(parsed);
        } catch (err) {
          console.error("Error parsing telemetry JSON:", err);
        }
      };

      ws.onclose = () => {
        setIsConnected(false);
        // Attempt reconnect every 2 seconds
        reconnectTimer = setTimeout(connect, 2000);
      };

      ws.onerror = (err) => {
        console.error("WebSocket error:", err);
        ws.close();
      };
    }

    connect();

    return () => {
      clearTimeout(reconnectTimer);
      if (wsRef.current) wsRef.current.close();
    };
  }, [wsUrl]);

  return { data, isConnected };
}
```

---

## 3. Real-Time Dashboard Component (`components/RetailDashboard.tsx`)

```tsx
import React from "react";
import { useRetailTelemetry } from "../hooks/useRetailTelemetry";

export default function RetailDashboard() {
  const { data, isConnected } = useRetailTelemetry();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-8">
      <div className="max-w-6xl mx-auto space-y-6">
        
        {/* Top Header */}
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div>
            <h1 className="text-3xl font-black text-cyan-400">Retail Intelligence Dashboard</h1>
            <p className="text-sm text-slate-400">SIH Edge Processing Telemetry</p>
          </div>
          <div className="flex items-center space-x-2">
            <span
              className={`w-3 h-3 rounded-full ${
                isConnected ? "bg-emerald-400 animate-pulse" : "bg-rose-500"
              }`}
            />
            <span className="text-sm font-semibold text-slate-300">
              {isConnected ? "Live Telemetry" : "Connecting to Edge..."}
            </span>
          </div>
        </div>

        {/* Top KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <h3 className="text-xs uppercase font-bold text-slate-400">Store Occupancy</h3>
            <p className="text-5xl font-extrabold text-white mt-2">
              {data?.total_store_occupancy ?? 0}
            </p>
            <span className="text-xs text-slate-500">Live shoppers detected</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <h3 className="text-xs uppercase font-bold text-slate-400">Queue Headcount</h3>
            <p className="text-5xl font-extrabold text-amber-400 mt-2">
              {data?.queue_count ?? 0}
            </p>
            <span className="text-xs text-slate-500">In checkout polygon</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <h3 className="text-xs uppercase font-bold text-slate-400">Max Dwell Time</h3>
            <p className="text-5xl font-extrabold text-rose-400 mt-2">
              {data?.max_wait_time_sec?.toFixed(1) ?? "0.0"}s
            </p>
            <span className="text-xs text-slate-500">Longest customer waiting</span>
          </div>
        </div>

        {/* Details Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Active Queue List */}
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <h3 className="text-sm font-bold text-slate-300 uppercase tracking-wider mb-4">
              Current Queue Members
            </h3>
            {data?.active_queue_details && data.active_queue_details.length > 0 ? (
              <div className="space-y-3">
                {data.active_queue_details.map((person) => (
                  <div
                    key={person.track_id}
                    className="flex justify-between items-center bg-slate-950 px-4 py-3 rounded-xl border border-slate-800"
                  >
                    <span className="font-mono text-amber-400">Shopper ID #{person.track_id}</span>
                    <span
                      className={`text-xs px-2.5 py-1 rounded-full font-bold ${
                        person.wait_time_sec > 20
                          ? "bg-rose-500/20 text-rose-400 border border-rose-500/30"
                          : "bg-emerald-500/20 text-emerald-400"
                      }`}
                    >
                      {person.wait_time_sec.toFixed(1)}s wait
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-slate-500 text-sm">No customers in queue.</p>
            )}
          </div>

          {/* Shelf Out-of-Stock Monitor */}
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <h3 className="text-sm font-bold text-slate-300 uppercase tracking-wider mb-4">
              Shelf Inventory (OOS Monitor)
            </h3>
            {data?.shelves && data.shelves.length > 0 ? (
              <div className="space-y-3">
                {data.shelves.map((shelf) => {
                  const isOutOfStock = shelf.status === "OUT_OF_STOCK";
                  const isLow = shelf.status === "LOW_STOCK";
                  return (
                    <div
                      key={shelf.shelf_id}
                      className="bg-slate-950 p-4 rounded-xl border border-slate-800 flex justify-between items-center"
                    >
                      <div>
                        <p className="font-bold text-white text-sm">{shelf.shelf_name}</p>
                        <p className="text-xs text-slate-500">
                          Count: {shelf.item_count} (Min: {shelf.min_threshold})
                        </p>
                      </div>
                      <span
                        className={`text-xs px-3 py-1 rounded-full font-black border ${
                          isOutOfStock
                            ? "bg-rose-500/20 text-rose-400 border-rose-500/30"
                            : isLow
                            ? "bg-amber-500/20 text-amber-400 border-amber-500/30"
                            : "bg-emerald-500/20 text-emerald-400 border-emerald-500/30"
                        }`}
                      >
                        {shelf.status}
                      </span>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="text-slate-500 text-sm">No shelves configured.</p>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}
```
