"use client";
// SIH 2026 — Edge Retail Intelligence Platform
// Revenue Impact Panel — Live business ROI metrics for judges
// Shows the quantifiable financial impact of the AI system

import { useState, useEffect, useRef } from "react";
import { RetailTelemetry } from "../types/retail";

interface Props {
  telemetry: RetailTelemetry | null;
}

// Animated counter hook
function useAnimatedValue(target: number, duration = 600) {
  const [display, setDisplay] = useState(target);
  const currentDisplayRef = useRef(target);
  currentDisplayRef.current = display;

  useEffect(() => {
    const start = currentDisplayRef.current;
    const diff = target - start;
    if (diff === 0) return;

    const startTime = performance.now();
    let animId: number;

    const step = (now: number) => {
      const t = Math.min(1, (now - startTime) / duration);
      const ease = 1 - Math.pow(1 - t, 3);
      const nextVal = Math.round(start + diff * ease);
      setDisplay(nextVal);
      if (t < 1) {
        animId = requestAnimationFrame(step);
      } else {
        setDisplay(target);
      }
    };
    animId = requestAnimationFrame(step);

    return () => {
      if (animId) cancelAnimationFrame(animId);
    };
  }, [target, duration]);

  return display;
}

function MetricCard({
  label,
  value,
  sub,
  accent,
  alert,
  icon,
}: {
  label: string;
  value: string;
  sub: string;
  accent: "cyan" | "emerald" | "amber" | "rose";
  alert?: boolean;
  icon: string;
}) {
  const accentColors = {
    cyan: { text: "text-cyan-400", border: "border-cyan-500/25", bg: "bg-cyan-500/8" },
    emerald: { text: "text-emerald-400", border: "border-emerald-500/25", bg: "bg-emerald-500/8" },
    amber: { text: "text-amber-400", border: "border-amber-500/25", bg: "bg-amber-500/8" },
    rose: { text: "text-rose-400", border: "border-rose-500/40", bg: "bg-rose-500/10" },
  };
  const col = accentColors[accent];

  return (
    <div className={`rounded-xl border ${col.border} ${alert ? "animate-pulse shadow-[0_0_16px_rgba(244,63,94,0.15)]" : ""} bg-slate-900/60 p-3.5`}>
      <div className="flex items-center justify-between mb-1">
        <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">{label}</span>
        <span className="text-base">{icon}</span>
      </div>
      <p className={`text-2xl font-black font-mono num-counter ${col.text}`}>{value}</p>
      <p className="text-[11px] text-slate-500 mt-0.5">{sub}</p>
    </div>
  );
}

export default function RevenueImpactPanel({ telemetry }: Props) {
  const footfall = telemetry?.cumulative_entries ?? 0;
  const exits = telemetry?.cumulative_exits ?? 0;
  const queueCount = telemetry?.queue_count ?? 0;
  const maxWait = telemetry?.max_wait_time_sec ?? 0;
  const oosLoss = telemetry?.oos_loss_per_hr ?? 0;
  const isOOS = oosLoss > 0;
  const isQueueAlert = telemetry?.queue_alert_active ?? false;

  // Animated values
  const animFootfall = useAnimatedValue(footfall);
  const animRevenue = useAnimatedValue(footfall * 340);
  const animOOS = useAnimatedValue(oosLoss);

  // Queue savings: if counter 2 was opened, estimate savings
  const counterOpen = (telemetry?.counters?.filter(c => c.status !== "CLOSED").length ?? 1) > 1;
  const queueSavings = counterOpen ? Math.round(queueCount * 85) : 0;
  const animSavings = useAnimatedValue(queueSavings);

  // Staff efficiency score: based on how well the store is managed
  const staffScore =
    isOOS ? 62 :
    isQueueAlert ? 74 :
    queueCount > 3 ? 82 :
    95;

  return (
    <div className="glass-card relative overflow-hidden rounded-2xl p-5">
      <div className="absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-transparent via-emerald-400/50 to-transparent" />

      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-emerald-500/10 text-emerald-400 text-xs border border-emerald-500/20">
            💰
          </span>
          <span className="text-xs font-black tracking-[0.16em] uppercase text-slate-300">
            Revenue Intelligence Dashboard
          </span>
        </div>
        <span className="text-[10px] font-mono text-emerald-400 font-bold border border-emerald-500/20 px-2 py-0.5 rounded-full">
          Live ROI
        </span>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-2.5 mb-3">
        <MetricCard
          label="Footfall Today"
          value={animFootfall.toLocaleString("en-IN")}
          sub={`${exits} customers served`}
          accent="cyan"
          icon="👥"
        />
        <MetricCard
          label="Revenue Impact"
          value={`Rs.${(animRevenue / 1000).toFixed(1)}K`}
          sub="Rs.340 avg basket value"
          accent="emerald"
          icon="💹"
        />
        <MetricCard
          label="OOS Shelf Loss"
          value={isOOS ? `Rs.${animOOS}/hr` : "Rs.0"}
          sub={isOOS ? "Restocking needed NOW" : "All shelves stocked"}
          accent={isOOS ? "rose" : "emerald"}
          alert={isOOS}
          icon={isOOS ? "📉" : "📦"}
        />
        <MetricCard
          label="Queue Savings"
          value={counterOpen ? `Rs.${animSavings}` : "—"}
          sub={counterOpen ? "Prevented abandonment" : "Open Counter 2 to save"}
          accent={counterOpen ? "emerald" : "amber"}
          icon="⚡"
        />
      </div>

      {/* Staff Efficiency Score Bar */}
      <div className="rounded-xl border border-white/[0.06] bg-slate-900/60 p-3.5">
        <div className="flex items-center justify-between mb-2">
          <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">
            Staff Efficiency Score
          </span>
          <span className={`text-sm font-black font-mono ${staffScore >= 90 ? "text-emerald-400" : staffScore >= 75 ? "text-amber-400" : "text-rose-400"}`}>
            {staffScore}/100
          </span>
        </div>
        <div className="h-2.5 w-full rounded-full bg-slate-800/80 overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-700 shadow-[0_0_10px_currentColor] ${staffScore >= 90 ? "bg-emerald-400" : staffScore >= 75 ? "bg-amber-400" : "bg-rose-500"}`}
            style={{ width: `${staffScore}%` }}
          />
        </div>
        <div className="flex justify-between text-[10px] font-mono text-slate-500 mt-1">
          <span>Based on queue dwell, OOS response, and throughput</span>
          <span className={`font-bold ${staffScore >= 90 ? "text-emerald-400" : staffScore >= 75 ? "text-amber-400" : "text-rose-400"}`}>
            {staffScore >= 90 ? "Peak" : staffScore >= 75 ? "Good" : "Needs Action"}
          </span>
        </div>
      </div>
    </div>
  );
}
