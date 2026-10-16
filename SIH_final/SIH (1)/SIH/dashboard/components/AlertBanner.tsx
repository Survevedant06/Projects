"use client";
// SIH 2026 — Cyber Obsidian Critical Alert Banner

interface Props {
  queueAlert: boolean;
  oosAlert: boolean;
  oosShelfName?: string;
  storeStatus?: string;
}

export default function AlertBanner({
  queueAlert,
  oosAlert,
  oosShelfName,
  storeStatus,
}: Props) {
  if (!queueAlert && !oosAlert) return null;

  return (
    <div className="relative overflow-hidden rounded-2xl border border-rose-500/40 bg-gradient-to-r from-rose-950/70 via-rose-900/30 to-slate-950/80 p-4 shadow-[0_0_40px_rgba(244,63,94,0.2)] backdrop-blur-xl">
      {/* Subtle diagonal safety warning lines on background */}
      <div className="pointer-events-none absolute inset-0 opacity-10 bg-[linear-gradient(45deg,transparent_25%,rgba(255,255,255,0.2)_50%,transparent_75%)] bg-[length:16px_16px]" />

      <div className="relative flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3.5">
          {/* Animated pulsing red emergency beacon */}
          <div className="relative flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl bg-rose-500/20 border border-rose-500/40 text-rose-400">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-xl bg-rose-400 opacity-20" />
            <span className="text-xl">🚨</span>
          </div>

          <div>
            <div className="flex items-center gap-2">
              <span className="text-[11px] font-black tracking-[0.16em] uppercase text-rose-400">
                CRITICAL STORE DIRECTIVE
              </span>
              {storeStatus && (
                <span className="rounded-full bg-rose-500/20 px-2 py-0.5 text-[10px] font-bold text-rose-300 border border-rose-500/30 font-mono">
                  {storeStatus}
                </span>
              )}
            </div>

            <div className="mt-0.5 flex flex-col gap-1 text-sm font-semibold text-rose-100">
              {queueAlert && (
                <p className="flex items-center gap-2">
                  <span className="text-rose-400">⚡</span>
                  Checkout Bottleneck: Dwell threshold exceeded. Dispatching auxiliary cashier recommendation.
                </p>
              )}
              {oosAlert && (
                <p className="flex items-center gap-2">
                  <span className="text-rose-400">📦</span>
                  Inventory Out-of-Stock: {oosShelfName || "Aisle 1 Rack"} requires immediate replenishment.
                </p>
              )}
            </div>
          </div>
        </div>

        {/* Live status badge */}
        <div className="flex items-center gap-2 sm:self-center">
          <span className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/30 bg-rose-950/60 px-3 py-1.5 text-xs font-bold text-rose-300 font-mono">
            <span className="h-2 w-2 rounded-full bg-rose-400 animate-pulse" />
            LIVE INTERVENTION REQUIRED
          </span>
        </div>
      </div>
    </div>
  );
}
