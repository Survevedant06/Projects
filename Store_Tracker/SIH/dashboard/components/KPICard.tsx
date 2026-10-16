"use client";
// SIH 2026 — Cyber Obsidian Metric Card

interface Props {
  label: string;
  value: string | number;
  unit?: string;
  accent?: "white" | "amber" | "rose" | "cyan" | "emerald";
  alert?: boolean;
  sub?: string;
  icon?: string;
  trend?: string;
}

const accentMap = {
  white: {
    text: "text-slate-100",
    glow: "",
    border: "hover:border-slate-700",
    iconBg: "bg-slate-800/60 text-slate-300 border-slate-700/50",
  },
  cyan: {
    text: "text-cyan-400 drop-shadow-[0_0_12px_rgba(34,211,238,0.3)]",
    glow: "hover:border-cyan-500/40",
    border: "hover:border-cyan-500/40",
    iconBg: "bg-cyan-500/10 text-cyan-400 border-cyan-500/30",
  },
  emerald: {
    text: "text-emerald-400 drop-shadow-[0_0_12px_rgba(16,185,129,0.3)]",
    glow: "hover:border-emerald-500/40",
    border: "hover:border-emerald-500/40",
    iconBg: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  },
  amber: {
    text: "text-amber-400 drop-shadow-[0_0_12px_rgba(245,158,11,0.3)]",
    glow: "hover:border-amber-500/40",
    border: "hover:border-amber-500/40",
    iconBg: "bg-amber-500/10 text-amber-400 border-amber-500/30",
  },
  rose: {
    text: "text-rose-400 drop-shadow-[0_0_12px_rgba(244,63,94,0.3)]",
    glow: "hover:border-rose-500/50",
    border: "border-rose-500/50",
    iconBg: "bg-rose-500/15 text-rose-400 border-rose-500/30",
  },
};

export default function KPICard({
  label,
  value,
  unit,
  accent = "white",
  alert = false,
  sub,
  icon,
  trend,
}: Props) {
  const currentAccent = alert ? accentMap.rose : accentMap[accent] || accentMap.white;

  return (
    <div
      className={`glass-card glass-card-hover relative overflow-hidden rounded-2xl p-5 ${
        alert
          ? "border-rose-500/50 shadow-[0_0_30px_rgba(244,63,94,0.15)] ring-1 ring-rose-500/30"
          : currentAccent.border
      }`}
    >
      {/* Top micro-highlight bar */}
      <div
        className={`absolute inset-x-0 top-0 h-[2px] ${
          alert
            ? "bg-gradient-to-r from-transparent via-rose-500 to-transparent"
            : accent === "cyan"
            ? "bg-gradient-to-r from-transparent via-cyan-400 to-transparent"
            : accent === "emerald"
            ? "bg-gradient-to-r from-transparent via-emerald-400 to-transparent"
            : accent === "amber"
            ? "bg-gradient-to-r from-transparent via-amber-400 to-transparent"
            : "bg-white/10"
        }`}
      />

      <div className="flex items-start justify-between">
        <span className="text-[11px] font-bold tracking-[0.14em] uppercase text-slate-400">
          {label}
        </span>
        {icon && (
          <span
            className={`flex h-7 w-7 items-center justify-center rounded-lg border text-xs font-semibold ${currentAccent.iconBg}`}
          >
            {icon}
          </span>
        )}
      </div>

      <div className="mt-3 flex items-baseline gap-1.5">
        <span
          className={`text-4xl font-black tracking-tight tabular-nums sm:text-5xl ${currentAccent.text}`}
        >
          {value}
        </span>
        {unit && (
          <span className="text-base font-semibold text-slate-500 uppercase tracking-wider">
            {unit}
          </span>
        )}
      </div>

      {(sub || trend) && (
        <div className="mt-3 flex items-center justify-between pt-2 border-t border-white/[0.04] text-[11px]">
          {sub && <span className="text-slate-400 font-medium truncate">{sub}</span>}
          {trend && (
            <span
              className={`font-semibold font-mono ${
                trend.startsWith("+")
                  ? "text-cyan-400"
                  : trend.startsWith("-")
                  ? "text-emerald-400"
                  : "text-slate-400"
              }`}
            >
              {trend}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
