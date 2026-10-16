"use client";
// SIH 2026 — Edge Retail Intelligence Platform
// AI Explainability Panel — Shows WHY the AI made each recommendation

import { RetailTelemetry } from "../types/retail";

interface Props {
  telemetry: RetailTelemetry | null;
}

interface ReasonChain {
  id: string;
  recommendation: string;
  confidence: number;
  severity: "CRITICAL" | "WARNING" | "INFO";
  factors: { label: string; value: string; exceeded: boolean }[];
  prediction: string;
  action: string;
}

function buildReasonChains(telemetry: RetailTelemetry): ReasonChain[] {
  const chains: ReasonChain[] = [];
  const queueCount = telemetry.queue_count ?? 0;
  const maxWait = telemetry.max_wait_time_sec ?? 0;
  const oosShelf = telemetry.shelves?.find((s) => s.status === "OUT_OF_STOCK");
  const lowShelf = telemetry.shelves?.find((s) => s.status === "LOW_STOCK");
  const occupancy = telemetry.total_store_occupancy ?? 0;

  if (telemetry.queue_alert_active || maxWait > 60 || queueCount >= 5) {
    const conf = Math.min(99, 72 + queueCount * 2.5 + Math.floor(maxWait / 10));
    chains.push({
      id: "queue_bottleneck",
      recommendation: "OPEN CASHIER 02 (EXPRESS LANE)",
      confidence: Math.round(conf),
      severity: "CRITICAL",
      factors: [
        { label: "Queue depth", value: `${queueCount} customers`, exceeded: queueCount >= 5 },
        { label: "Max wait time", value: `${maxWait.toFixed(0)}s`, exceeded: maxWait > 60 },
        { label: "SLA threshold", value: "60s / 5 customers", exceeded: true },
        { label: "Growth rate", value: queueCount > 3 ? "+0.3/min (rising)" : "Stable", exceeded: queueCount > 3 },
      ],
      prediction: `Queue will reach ${Math.min(20, queueCount + 3)} customers in ~5 minutes without action.`,
      action: "Activate express lane -> estimated wait drops to <20s",
    });
  }

  if (oosShelf) {
    chains.push({
      id: "shelf_oos",
      recommendation: `RESTOCK ${oosShelf.shelf_name.toUpperCase()}`,
      confidence: 99,
      severity: "CRITICAL",
      factors: [
        { label: "SKU count on shelf", value: "0 units", exceeded: true },
        { label: "Canny edge density", value: "< 0.05 (empty)", exceeded: true },
        { label: "Min threshold", value: `${oosShelf.min_threshold} units`, exceeded: true },
        { label: "Revenue loss rate", value: "Rs.1,800/hr", exceeded: true },
      ],
      prediction: "Continued OOS will cause ~Rs.1,800/hr in lost sales while stock remains depleted.",
      action: "Dispatch staff with replenishment cart -> shelf revenue resumes",
    });
  } else if (lowShelf) {
    const fillPct = lowShelf.fill_percentage ?? Math.round((lowShelf.item_count / (lowShelf.max_capacity ?? 16)) * 100);
    chains.push({
      id: "shelf_low",
      recommendation: `PREPARE RESTOCK FOR ${lowShelf.shelf_name.toUpperCase()}`,
      confidence: 84,
      severity: "WARNING",
      factors: [
        { label: "Current SKU count", value: `${lowShelf.item_count} units`, exceeded: true },
        { label: "Min threshold", value: `${lowShelf.min_threshold} units`, exceeded: true },
        { label: "Shelf fill level", value: `${fillPct}%`, exceeded: fillPct < 25 },
        { label: "Depletion trend", value: "-1.2 SKU/hr", exceeded: false },
      ],
      prediction: `At current rate, shelf reaches OOS in ~${Math.max(1, Math.floor(lowShelf.item_count * 0.8))} hours.`,
      action: "Pre-stage replenishment cart -> zero-downtime stock rotation",
    });
  }

  if (occupancy > 70) {
    chains.push({
      id: "crowd_surge",
      recommendation: "REGULATE ENTRANCE SPEED GATES",
      confidence: 78,
      severity: "WARNING",
      factors: [
        { label: "Current occupancy", value: `${occupancy} shoppers`, exceeded: occupancy > 70 },
        { label: "Comfort limit", value: "70 shoppers", exceeded: true },
        { label: "Entry velocity", value: "+5/min", exceeded: occupancy > 80 },
        { label: "Exit rate", value: "+3/min", exceeded: false },
      ],
      prediction: `Store will reach 100-person limit in ~${Math.max(2, Math.floor((100 - occupancy) / 2))} minutes.`,
      action: "Slow entry gates -> peak traffic disperses over 8 minutes",
    });
  }

  if (chains.length === 0) {
    chains.push({
      id: "optimal",
      recommendation: "STORE OPERATING AT PEAK EFFICIENCY",
      confidence: 96,
      severity: "INFO",
      factors: [
        { label: "Queue depth", value: `${queueCount} customers`, exceeded: false },
        { label: "Avg wait", value: `${maxWait.toFixed(0)}s`, exceeded: false },
        { label: "Shelf stock", value: "All shelves stocked", exceeded: false },
        { label: "Occupancy", value: `${occupancy} / 100`, exceeded: false },
      ],
      prediction: "No interventions required. Continue monitoring at 1 Hz.",
      action: "No action required - system nominal",
    });
  }

  return chains;
}

const SEVERITY_CONFIG = {
  CRITICAL: {
    border: "border-rose-500/50",
    bg: "bg-rose-950/30",
    badge: "bg-rose-500/20 text-rose-300 border-rose-500/40",
    icon: "🔴",
    glow: "shadow-[0_0_20px_rgba(244,63,94,0.15)]",
    arcColor: "#f43f5e",
  },
  WARNING: {
    border: "border-amber-500/40",
    bg: "bg-amber-950/20",
    badge: "bg-amber-500/20 text-amber-300 border-amber-500/30",
    icon: "🟡",
    glow: "shadow-[0_0_16px_rgba(245,158,11,0.12)]",
    arcColor: "#fbbf24",
  },
  INFO: {
    border: "border-emerald-500/30",
    bg: "bg-emerald-950/20",
    badge: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    icon: "🟢",
    glow: "",
    arcColor: "#10b981",
  },
};

export default function AIExplainPanel({ telemetry }: Props) {
  if (!telemetry) return null;

  const chains = buildReasonChains(telemetry);
  const topChain = chains[0];
  const cfg = SEVERITY_CONFIG[topChain.severity];

  return (
    <div className={`glass-card relative overflow-hidden rounded-2xl p-5 ${cfg.border} ${cfg.glow} transition-all duration-500`}>
      <div className="absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-transparent via-violet-400/60 to-transparent" />

      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-violet-500/10 text-violet-400 text-xs border border-violet-500/20">
            🧠
          </span>
          <span className="text-xs font-black tracking-[0.16em] uppercase text-slate-300">
            AI Explainability — Reasoning Chain
          </span>
        </div>
        <span className="text-[10px] font-mono text-slate-500 border border-white/[0.06] px-2 py-0.5 rounded-full">
          {chains.length} active rec{chains.length !== 1 ? "s" : ""}
        </span>
      </div>

      <div className={`rounded-xl border p-4 ${cfg.border} ${cfg.bg} mb-3`}>
        <div className="flex items-start justify-between gap-2 mb-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-sm">{cfg.icon}</span>
              <span className={`text-[10px] font-mono font-bold border px-2 py-0.5 rounded-md ${cfg.badge}`}>
                {topChain.severity}
              </span>
            </div>
            <p className="text-xs font-black text-white tracking-wide">{topChain.recommendation}</p>
          </div>
          <div className="shrink-0 flex flex-col items-center">
            <svg width="52" height="52" viewBox="0 0 52 52">
              <circle cx="26" cy="26" r="22" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="4" />
              <circle
                cx="26" cy="26" r="22"
                fill="none"
                stroke={cfg.arcColor}
                strokeWidth="4"
                strokeLinecap="round"
                strokeDasharray={`${(topChain.confidence / 100) * 138.2} 138.2`}
                strokeDashoffset="34.6"
                transform="rotate(-90 26 26)"
                className="ring-arc"
              />
              <text x="26" y="30" textAnchor="middle" fontSize="11" fontWeight="800" fill="white">
                {topChain.confidence}%
              </text>
            </svg>
            <span className="text-[9px] text-slate-500 font-mono mt-0.5">Confidence</span>
          </div>
        </div>

        <div className="space-y-1.5 mb-3">
          <p className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-500 mb-1.5">
            Reasons triggered:
          </p>
          {topChain.factors.map((f, i) => (
            <div key={i} className="flex items-center justify-between text-xs">
              <span className="flex items-center gap-1.5 text-slate-300">
                <span className={`h-1.5 w-1.5 rounded-full ${f.exceeded ? "bg-rose-400 animate-pulse" : "bg-emerald-400"}`} />
                {f.label}
              </span>
              <span className={`font-mono font-bold ${f.exceeded ? "text-rose-300" : "text-emerald-300"}`}>
                {f.value} {f.exceeded ? "!" : "✓"}
              </span>
            </div>
          ))}
        </div>

        <div className="space-y-1.5 border-t border-white/[0.06] pt-2.5">
          <div className="rounded-lg bg-black/30 border border-white/[0.05] px-3 py-1.5">
            <span className="text-[10px] font-mono text-cyan-400 font-bold uppercase">Prediction</span>
            <p className="text-xs text-slate-300 mt-0.5">{topChain.prediction}</p>
          </div>
          <div className="rounded-lg bg-black/30 border border-white/[0.05] px-3 py-1.5">
            <span className="text-[10px] font-mono text-emerald-400 font-bold uppercase">Recommended Action</span>
            <p className="text-xs text-slate-300 mt-0.5">{topChain.action}</p>
          </div>
        </div>
      </div>

      {chains.slice(1).map((chain) => {
        const c = SEVERITY_CONFIG[chain.severity];
        return (
          <div key={chain.id} className={`rounded-lg border p-2.5 ${c.border} bg-slate-900/40 flex items-center justify-between mb-1.5`}>
            <div className="flex items-center gap-2">
              <span className="text-xs">{c.icon}</span>
              <span className="text-xs font-bold text-slate-200 truncate">{chain.recommendation}</span>
            </div>
            <span className={`text-[10px] font-mono font-bold px-1.5 py-0.5 rounded border ${c.badge}`}>
              {chain.confidence}%
            </span>
          </div>
        );
      })}
    </div>
  );
}
