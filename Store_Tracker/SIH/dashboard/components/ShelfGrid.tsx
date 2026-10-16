"use client";
// SIH 2026 — Cyber Obsidian Shelf Inventory Monitor

import { ShelfStatus } from "../types/retail";

interface Props {
  shelves: ShelfStatus[];
}

const statusConfig = {
  NORMAL: {
    badge: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
    bar: "bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.5)]",
    icon: "✓",
    label: "Optimal",
  },
  LOW_STOCK: {
    badge: "bg-amber-500/15 text-amber-400 border-amber-500/30",
    bar: "bg-amber-400 shadow-[0_0_10px_rgba(245,158,11,0.5)]",
    icon: "⚠",
    label: "Low Stock",
  },
  OUT_OF_STOCK: {
    badge: "bg-rose-500/20 text-rose-400 border-rose-500/40",
    bar: "bg-rose-500 shadow-[0_0_12px_rgba(244,63,94,0.6)]",
    icon: "✕",
    label: "Stock Out",
  },
};

export default function ShelfGrid({ shelves }: Props) {
  const alertCount = shelves.filter((s) => s.status !== "NORMAL").length;

  return (
    <div className="glass-card relative flex flex-col overflow-hidden rounded-2xl p-6 h-full">
      {/* Top highlight */}
      <div className="absolute inset-x-0 top-0 h-[1px] bg-gradient-to-r from-transparent via-cyan-400/30 to-transparent" />

      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-xs font-black uppercase tracking-[0.16em] text-slate-400">
            Shelf Inventory Radar
          </h3>
          <p className="text-[11px] text-slate-500 mt-0.5">Canny edge-density occupancy AI</p>
        </div>
        <span
          className={`rounded-full px-2.5 py-1 text-xs font-mono font-bold border ${
            alertCount > 0
              ? "bg-rose-500/15 text-rose-300 border-rose-500/30 animate-pulse"
              : "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
          }`}
        >
          {alertCount > 0 ? `${alertCount} Stock Alerts` : "All Shelves Optimal"}
        </span>
      </div>

      {shelves.length === 0 ? (
        <p className="text-slate-500 text-sm py-10 text-center">No shelf zones active</p>
      ) : (
        <div className="custom-scroll space-y-3.5 overflow-y-auto max-h-72 pr-1">
          {shelves.map((shelf) => {
            const cfg = statusConfig[shelf.status] || statusConfig.NORMAL;
            const fillPct =
              shelf.fill_percentage !== undefined
                ? shelf.fill_percentage
                : shelf.max_capacity && shelf.max_capacity > 0
                ? Math.min(100, Math.round((shelf.item_count / shelf.max_capacity) * 100))
                : shelf.min_threshold > 0
                ? Math.min(100, Math.round((shelf.item_count / (shelf.min_threshold * 4)) * 100))
                : 100;

            return (
              <div
                key={shelf.shelf_id}
                className="rounded-xl border border-white/[0.06] bg-slate-900/60 p-4 transition-all hover:border-white/10"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <h4 className="text-sm font-bold text-slate-100">{shelf.shelf_name}</h4>
                    <span className="text-[10px] font-mono text-slate-400">
                      Zone ID: {shelf.shelf_id}
                    </span>
                  </div>
                  <span
                    className={`flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-bold border ${cfg.badge}`}
                  >
                    <span>{cfg.icon}</span> {cfg.label}
                  </span>
                </div>

                {/* Progress bar and metrics */}
                <div className="mt-3">
                  <div className="flex justify-between text-[11px] font-mono text-slate-400 mb-1.5">
                    <span>
                      Detected: <strong className="text-white">{shelf.item_count}</strong> SKUs
                    </span>
                    <span>
                      Threshold: <strong className="text-slate-400">{shelf.min_threshold}</strong>
                    </span>
                  </div>

                  <div className="h-2 w-full rounded-full bg-slate-800/80 overflow-hidden p-0.5 border border-white/[0.04]">
                    <div
                      className={`h-full rounded-full transition-all duration-700 ${cfg.bar}`}
                      style={{ width: `${Math.max(4, fillPct)}%` }}
                    />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
