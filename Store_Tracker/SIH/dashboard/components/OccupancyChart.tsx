"use client";
// SIH 2026 — Cyber Obsidian Real-time Area Chart (Recharts)

import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { OccupancyDataPoint } from "../types/retail";

interface Props {
  history: OccupancyDataPoint[];
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className="rounded-xl border border-white/10 bg-slate-900/95 px-3.5 py-2.5 shadow-2xl backdrop-blur-xl">
        <div className="flex items-center justify-between gap-4 border-b border-white/[0.08] pb-1.5 mb-2">
          <span className="text-[10px] font-mono tracking-widest text-slate-400">
            TIMESTAMP
          </span>
          <span className="text-xs font-mono font-bold text-white">{label}</span>
        </div>
        <div className="space-y-1.5">
          {payload.map((p: { color: string; name: string; value: number }, i: number) => (
            <div key={i} className="flex items-center justify-between gap-6 text-xs">
              <span className="flex items-center gap-1.5 font-medium text-slate-300">
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: p.color }}
                />
                {p.name}
              </span>
              <span className="font-mono font-bold" style={{ color: p.color }}>
                {p.value} <span className="text-[10px] text-slate-500 font-normal">ppl</span>
              </span>
            </div>
          ))}
        </div>
      </div>
    );
  }
  return null;
};

export default function OccupancyChart({ history }: Props) {
  return (
    <div className="glass-card relative overflow-hidden rounded-2xl p-6">
      {/* Top micro-highlight */}
      <div className="absolute inset-x-0 top-0 h-[1px] bg-gradient-to-r from-transparent via-cyan-400/40 to-transparent" />

      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between mb-6">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-xs font-black uppercase tracking-[0.18em] text-slate-400">
              Live Store Footfall & Queue Concurrency
            </h3>
            <span className="rounded-full bg-cyan-500/10 px-2 py-0.5 text-[10px] font-bold text-cyan-400 border border-cyan-500/20 font-mono">
              60s Rolling Buffer
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Synchronized 1 Hz on-device edge telemetry stream
          </p>
        </div>

        {/* Legend */}
        <div className="flex items-center gap-4 text-xs font-semibold">
          <div className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-cyan-400 shadow-[0_0_8px_rgba(34,211,238,0.6)]" />
            <span className="text-slate-300">Store Occupancy</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-amber-400 shadow-[0_0_8px_rgba(245,158,11,0.6)]" />
            <span className="text-slate-300">Checkout Queue</span>
          </div>
        </div>
      </div>

      {history.length < 3 ? (
        <div className="flex h-44 flex-col items-center justify-center text-slate-500 text-sm">
          <div className="h-5 w-5 animate-spin rounded-full border-2 border-cyan-400 border-t-transparent mb-2" />
          Buffering live camera telemetry...
        </div>
      ) : (
        <div className="h-52 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={history} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="cyanArea" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#22d3ee" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="amberArea" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#fbbf24" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#fbbf24" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
              <XAxis
                dataKey="time"
                tick={{ fill: "#64748b", fontSize: 10, fontFamily: "monospace" }}
                tickLine={false}
                axisLine={false}
              />
              <YAxis
                tick={{ fill: "#64748b", fontSize: 10, fontFamily: "monospace" }}
                tickLine={false}
                axisLine={false}
                width={36}
              />
              <Tooltip content={<CustomTooltip />} />
              <Area
                type="monotone"
                dataKey="occupancy"
                name="Store Occupancy"
                stroke="#22d3ee"
                strokeWidth={2.5}
                fill="url(#cyanArea)"
                dot={false}
                isAnimationActive={false}
              />
              <Area
                type="monotone"
                dataKey="queue"
                name="Checkout Queue"
                stroke="#fbbf24"
                strokeWidth={2.5}
                fill="url(#amberArea)"
                dot={false}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
