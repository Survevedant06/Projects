"use client";
// SIH 2026 — Cyber Obsidian Multi-Counter Matrix

import { CounterStatus } from "../types/retail";

interface Props {
  counters: CounterStatus[];
}

const statusConfig = {
  OPEN: {
    badge: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
    border: "border-white/[0.06] hover:border-emerald-500/30",
    glow: "",
    dot: "bg-emerald-400",
  },
  BUSY: {
    badge: "bg-amber-500/15 text-amber-400 border-amber-500/30",
    border: "border-amber-500/30 hover:border-amber-500/50",
    glow: "shadow-[0_0_20px_rgba(245,158,11,0.1)]",
    dot: "bg-amber-400",
  },
  CRITICAL: {
    badge: "bg-rose-500/20 text-rose-400 border-rose-500/40",
    border: "border-rose-500/40 hover:border-rose-500/60",
    glow: "shadow-[0_0_25px_rgba(244,63,94,0.15)]",
    dot: "bg-rose-400 animate-pulse",
  },
  CLOSED: {
    badge: "bg-slate-800 text-slate-500 border-slate-700",
    border: "border-white/[0.03] opacity-60",
    glow: "",
    dot: "bg-slate-600",
  },
};

function formatWait(sec: number): string {
  if (sec < 60) return `${sec.toFixed(0)}s`;
  return `${(sec / 60).toFixed(1)}m`;
}

export default function CounterGrid({ counters }: Props) {
  const activeCount = counters.filter((c) => c.status !== "CLOSED").length;

  return (
    <div className="glass-card relative flex flex-col overflow-hidden rounded-2xl p-6 h-full">
      {/* Top highlight */}
      <div className="absolute inset-x-0 top-0 h-[1px] bg-gradient-to-r from-transparent via-emerald-400/30 to-transparent" />

      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-xs font-black uppercase tracking-[0.16em] text-slate-400">
            Cashier Checkout Matrix
          </h3>
          <p className="text-[11px] text-slate-500 mt-0.5">Multi-counter lane dwell balancer</p>
        </div>
        <span className="rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs font-mono font-bold text-emerald-400 border border-emerald-500/20">
          {activeCount} of {counters.length} Lanes Active
        </span>
      </div>

      {counters.length === 0 ? (
        <p className="text-slate-500 text-sm py-10 text-center">No counter lanes initialized</p>
      ) : (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {counters.map((counter) => {
            const cfg = statusConfig[counter.status] || statusConfig.OPEN;
            return (
              <div
                key={counter.counter_id}
                className={`rounded-xl border bg-slate-900/60 p-4 transition-all ${cfg.border} ${cfg.glow}`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className={`h-2 w-2 rounded-full ${cfg.dot}`} />
                    <span className="text-xs font-bold text-slate-200 truncate">
                      {counter.name}
                    </span>
                  </div>
                  <span
                    className={`rounded px-1.5 py-0.5 text-[10px] font-mono font-bold border ${cfg.badge}`}
                  >
                    {counter.status}
                  </span>
                </div>

                <div className="mt-3 flex items-baseline justify-between border-t border-white/[0.04] pt-2.5">
                  <div>
                    <span className="text-[10px] font-mono uppercase text-slate-500">
                      Queue
                    </span>
                    <p className="text-2xl font-black font-mono text-white">
                      {counter.queue_count}
                    </p>
                  </div>
                  <div>
                    <span className="text-[10px] font-mono uppercase text-slate-500">
                      Est. Dwell
                    </span>
                    <p className="text-2xl font-black font-mono text-cyan-400">
                      {formatWait(counter.wait_time_sec)}
                    </p>
                  </div>
                  {counter.predicted_queue_5m !== undefined && (
                    <div>
                      <span className="text-[10px] font-mono uppercase text-slate-500">
                        +5m Trend
                      </span>
                      <p className="text-2xl font-black font-mono text-amber-400">
                        {counter.predicted_queue_5m}
                      </p>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
