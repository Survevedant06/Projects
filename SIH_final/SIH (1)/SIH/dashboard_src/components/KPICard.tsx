"use client";
// SIH 2026 — Reusable KPI Metric Card

interface Props {
  label: string;
  value: string | number;
  unit?: string;
  accent?: "white" | "amber" | "rose" | "cyan" | "emerald";
  alert?: boolean;
  sub?: string;
}

const accentMap: Record<string, string> = {
  white: "text-white",
  amber: "text-amber-400",
  rose: "text-rose-400",
  cyan: "text-cyan-400",
  emerald: "text-emerald-400",
};

export default function KPICard({
  label,
  value,
  unit,
  accent = "white",
  alert = false,
  sub,
}: Props) {
  return (
    <div
      className={`bg-slate-900 border rounded-2xl p-6 transition-all duration-300 ${
        alert
          ? "border-rose-500/60 shadow-lg shadow-rose-500/10"
          : "border-slate-800"
      }`}
    >
      <h3 className="text-xs uppercase font-bold tracking-widest text-slate-400 mb-1">
        {label}
      </h3>
      <p className={`text-5xl font-extrabold mt-2 ${accentMap[accent]}`}>
        {value}
        {unit && <span className="text-2xl ml-1 text-slate-500">{unit}</span>}
      </p>
      {sub && <p className="text-xs text-slate-500 mt-1">{sub}</p>}
    </div>
  );
}
