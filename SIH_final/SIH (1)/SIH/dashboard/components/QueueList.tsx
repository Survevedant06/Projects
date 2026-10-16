"use client";
// SIH 2026 — Cyber Obsidian Queue Dwell List

import { QueueMember } from "../types/retail";

interface Props {
  members: QueueMember[];
  alertThresholdSec?: number;
}

export default function QueueList({ members, alertThresholdSec = 20 }: Props) {
  return (
    <div className="glass-card relative flex flex-col overflow-hidden rounded-2xl p-6 h-full">
      {/* Top highlight */}
      <div className="absolute inset-x-0 top-0 h-[1px] bg-gradient-to-r from-transparent via-amber-400/30 to-transparent" />

      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-xs font-black uppercase tracking-[0.16em] text-slate-400">
            Active Queue Roster
          </h3>
          <p className="text-[11px] text-slate-500 mt-0.5">ByteTrack persistent track IDs</p>
        </div>
        <span className="rounded-full bg-amber-500/10 px-2.5 py-1 text-xs font-mono font-bold text-amber-400 border border-amber-500/20">
          {members.length} {members.length === 1 ? "Shopper" : "Shoppers"}
        </span>
      </div>

      {members.length === 0 ? (
        <div className="flex flex-1 flex-col items-center justify-center py-10 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xl mb-3">
            ✓
          </div>
          <p className="text-sm font-semibold text-slate-300">Checkout Queue Clear</p>
          <p className="text-xs text-slate-500 mt-0.5">No bottleneck detected in zone</p>
        </div>
      ) : (
        <div className="custom-scroll space-y-2.5 overflow-y-auto max-h-72 pr-1">
          {[...members]
            .sort((a, b) => b.wait_time_sec - a.wait_time_sec)
            .map((person) => {
              const isOver = person.wait_time_sec > alertThresholdSec;
              return (
                <div
                  key={person.track_id}
                  className={`flex items-center justify-between rounded-xl border p-3 transition-all ${
                    isOver
                      ? "border-rose-500/40 bg-rose-500/10 shadow-[0_0_15px_rgba(244,63,94,0.15)]"
                      : "border-white/[0.05] bg-slate-900/60 hover:border-white/10"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div
                      className={`flex h-8 w-8 items-center justify-center rounded-lg font-mono text-xs font-bold border ${
                        isOver
                          ? "bg-rose-500/20 text-rose-300 border-rose-500/30"
                          : "bg-slate-800 text-slate-300 border-white/[0.06]"
                      }`}
                    >
                      #{person.track_id}
                    </div>
                    <div>
                      <span className="text-xs font-bold text-slate-200">
                        Shopper {person.track_id}
                      </span>
                      <p className="text-[10px] text-slate-500 font-mono">
                        Zone: Counter 1 Queue
                      </p>
                    </div>
                  </div>

                  <span
                    className={`rounded-lg px-2.5 py-1 text-xs font-mono font-bold border ${
                      isOver
                        ? "bg-rose-500/20 text-rose-300 border-rose-500/40 animate-pulse"
                        : "bg-emerald-500/15 text-emerald-400 border-emerald-500/30"
                    }`}
                  >
                    {person.wait_time_sec.toFixed(1)}s
                  </span>
                </div>
              );
            })}
        </div>
      )}
    </div>
  );
}
