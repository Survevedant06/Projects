"use client";
// SIH 2026 — Prescriptive Action Directives (AI Store Manager Copilot)

import { useState } from "react";
import { RetailTelemetry } from "../types/retail";

interface Props {
  telemetry: RetailTelemetry | null;
}

export default function CopilotDirectives({ telemetry }: Props) {
  const [acknowledgedList, setAcknowledgedList] = useState<string[]>([]);

  if (!telemetry) return null;

  const queueCount = telemetry.queue_count ?? 0;
  const maxWait = telemetry.max_wait_time_sec ?? 0;
  const oosShelf = telemetry.shelves?.find((s) => s.status === "OUT_OF_STOCK");
  const lowShelf = telemetry.shelves?.find((s) => s.status === "LOW_STOCK");

  const directives: { id: string; type: "CRITICAL" | "WARNING" | "INFO"; action: string; reason: string }[] = [];

  if (telemetry.queue_alert_active || maxWait > 60 || queueCount >= 5) {
    directives.push({
      id: "dir_open_counter2",
      type: "CRITICAL",
      action: "ACTIVATE CASHIER 02 (EXPRESS LANE)",
      reason: `Queue dwell (${maxWait.toFixed(0)}s) exceeds service limit with ${queueCount} waiting shoppers.`,
    });
  }

  if (oosShelf) {
    directives.push({
      id: "dir_restock_oos",
      type: "CRITICAL",
      action: `RESTOCK ${oosShelf.shelf_name.toUpperCase()}`,
      reason: `Canny edge-density confirmed 0 SKUs remaining on shelf rack.`,
    });
  } else if (lowShelf) {
    directives.push({
      id: "dir_restock_low",
      type: "WARNING",
      action: `PREPARE RESTOCK FOR ${lowShelf.shelf_name.toUpperCase()}`,
      reason: `Inventory below safety buffer (${lowShelf.item_count}/${lowShelf.min_threshold} units).`,
    });
  }

  if (telemetry.total_store_occupancy > 70) {
    directives.push({
      id: "dir_gate_regulation",
      type: "WARNING",
      action: "REGULATE ENTRANCE SPEED GATES",
      reason: `Store volume at ${telemetry.total_store_occupancy} shoppers approaching comfort limits.`,
    });
  }

  if (directives.length === 0) {
    directives.push({
      id: "dir_optimal",
      type: "INFO",
      action: "STORE OPERATING AT PEAK EFFICIENCY",
      reason: "Footfall velocity, cashier queue times, and shelf stock are within nominal thresholds.",
    });
  }

  const handleAcknowledge = (id: string) => {
    setAcknowledgedList((prev) => [...prev, id]);
  };

  return (
    <div className="glass-card relative overflow-hidden rounded-2xl p-5">
      <div className="flex items-center justify-between border-b border-white/[0.06] pb-3 mb-3">
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-cyan-500/10 text-cyan-400 text-xs font-bold border border-cyan-500/20">
            🤖
          </span>
          <span className="text-xs font-black tracking-[0.16em] uppercase text-slate-300">
            AI Autonomous Operations Copilot
          </span>
        </div>
        <span className="text-[10px] font-mono text-slate-500">
          Decision Engine: Active
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {directives.map((dir) => {
          const isAck = acknowledgedList.includes(dir.id);
          const isCrit = dir.type === "CRITICAL";
          const isWarn = dir.type === "WARNING";

          return (
            <div
              key={dir.id}
              className={`rounded-xl border p-3.5 transition-all flex flex-col justify-between gap-2.5 ${
                isAck
                  ? "border-emerald-500/30 bg-emerald-950/20 opacity-70"
                  : isCrit
                  ? "border-rose-500/40 bg-rose-950/30 shadow-[0_0_20px_rgba(244,63,94,0.15)]"
                  : isWarn
                  ? "border-amber-500/40 bg-amber-950/20"
                  : "border-white/[0.06] bg-slate-900/60"
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span
                    className={`rounded px-1.5 py-0.5 text-[9px] font-mono font-black border ${
                      isAck
                        ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/30"
                        : isCrit
                        ? "bg-rose-500/20 text-rose-300 border-rose-500/30"
                        : isWarn
                        ? "bg-amber-500/20 text-amber-300 border-amber-500/30"
                        : "bg-cyan-500/20 text-cyan-300 border-cyan-500/30"
                    }`}
                  >
                    {isAck ? "✓ ACKNOWLEDGED" : dir.type}
                  </span>
                  <span className="text-[10px] font-mono text-slate-500">Real-time Directive</span>
                </div>
                <h4 className="text-xs font-bold text-slate-100">{dir.action}</h4>
                <p className="text-[11px] text-slate-400 mt-1 leading-relaxed">{dir.reason}</p>
              </div>

              {!isAck && dir.type !== "INFO" && (
                <button
                  onClick={() => handleAcknowledge(dir.id)}
                  className="mt-1 self-start rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1 text-[11px] font-mono font-bold text-cyan-300 transition-all hover:bg-cyan-500 hover:text-slate-950 shadow-sm"
                >
                  ✓ Acknowledge & Log Action
                </button>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
