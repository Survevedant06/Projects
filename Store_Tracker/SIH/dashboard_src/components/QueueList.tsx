"use client";
// SIH 2026 — Live Queue Member Scrollable List

import { QueueMember } from "../types/retail";

interface Props {
  members: QueueMember[];
  alertThresholdSec?: number;
}

export default function QueueList({ members, alertThresholdSec = 20 }: Props) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-xs uppercase font-bold tracking-widest text-slate-400">
          Current Queue Members
        </h3>
        <span className="text-xs text-slate-500 font-mono">
          {members.length} in queue
        </span>
      </div>

      {members.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-8 text-slate-600">
          <span className="text-3xl mb-2">✓</span>
          <p className="text-sm">Queue clear — no customers waiting</p>
        </div>
      ) : (
        <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
          {[...members]
            .sort((a, b) => b.wait_time_sec - a.wait_time_sec)
            .map((person) => {
              const isOverThreshold = person.wait_time_sec > alertThresholdSec;
              return (
                <div
                  key={person.track_id}
                  className={`flex justify-between items-center px-4 py-3 rounded-xl border ${
                    isOverThreshold
                      ? "bg-rose-500/5 border-rose-500/30"
                      : "bg-slate-950 border-slate-800"
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <span className="text-slate-500 text-xs">👤</span>
                    <span className="font-mono text-amber-400 text-sm">
                      Shopper #{person.track_id}
                    </span>
                  </div>
                  <span
                    className={`text-xs px-2.5 py-1 rounded-full font-bold border ${
                      isOverThreshold
                        ? "bg-rose-500/20 text-rose-300 border-rose-500/30"
                        : "bg-emerald-500/20 text-emerald-400 border-emerald-500/30"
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
