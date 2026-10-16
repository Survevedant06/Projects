"use client";
// SIH 2026 — Shelf Inventory OOS Status Grid

import { ShelfStatus } from "../types/retail";

interface Props {
  shelves: ShelfStatus[];
}

const statusConfig = {
  NORMAL: {
    badge: "bg-emerald-500/20 text-emerald-400 border-emerald-500/30",
    bar: "bg-emerald-500",
    icon: "✓",
  },
  LOW_STOCK: {
    badge: "bg-amber-500/20 text-amber-400 border-amber-500/30",
    bar: "bg-amber-400",
    icon: "⚠",
  },
  OUT_OF_STOCK: {
    badge: "bg-rose-500/20 text-rose-400 border-rose-500/30",
    bar: "bg-rose-500",
    icon: "✕",
  },
};

export default function ShelfGrid({ shelves }: Props) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-xs uppercase font-bold tracking-widest text-slate-400">
          Shelf Inventory Monitor
        </h3>
        <span className="text-xs text-slate-500 font-mono">
          {shelves.filter((s) => s.status !== "NORMAL").length} alert
          {shelves.filter((s) => s.status !== "NORMAL").length !== 1 ? "s" : ""}
        </span>
      </div>

      {shelves.length === 0 ? (
        <p className="text-slate-600 text-sm py-8 text-center">
          No shelves configured
        </p>
      ) : (
        <div className="space-y-3">
          {shelves.map((shelf) => {
            const cfg = statusConfig[shelf.status] ?? statusConfig.NORMAL;
            const fillPct =
              shelf.min_threshold > 0
                ? Math.min(
                    100,
                    Math.round((shelf.item_count / shelf.min_threshold) * 100)
                  )
                : 100;

            return (
              <div
                key={shelf.shelf_id}
                className="bg-slate-950 rounded-xl border border-slate-800 p-4"
              >
                <div className="flex justify-between items-start mb-2">
                  <div>
                    <p className="font-bold text-white text-sm">
                      {shelf.shelf_name}
                    </p>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Count: {shelf.item_count} &nbsp;/&nbsp; Min threshold:{" "}
                      {shelf.min_threshold}
                    </p>
                  </div>
                  <span
                    className={`text-xs px-2.5 py-1 rounded-full font-black border flex items-center gap-1 ${cfg.badge}`}
                  >
                    {cfg.icon} {shelf.status.replace("_", " ")}
                  </span>
                </div>
                {/* Stock fill bar */}
                <div className="w-full bg-slate-800 rounded-full h-1.5 mt-2">
                  <div
                    className={`${cfg.bar} h-1.5 rounded-full transition-all duration-700`}
                    style={{ width: `${fillPct}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
