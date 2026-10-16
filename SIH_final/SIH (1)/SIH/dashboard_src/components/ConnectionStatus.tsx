"use client";
// SIH 2026 — Connection Status Indicator

interface Props {
  isConnected: boolean;
  reconnectCount: number;
}

export default function ConnectionStatus({ isConnected, reconnectCount }: Props) {
  return (
    <div className="flex items-center gap-2">
      <span
        className={`w-2.5 h-2.5 rounded-full ${
          isConnected ? "bg-emerald-400 animate-pulse" : "bg-rose-500"
        }`}
      />
      <span className="text-sm font-semibold text-slate-300">
        {isConnected
          ? "Live Edge Telemetry"
          : reconnectCount > 0
          ? `Reconnecting… (attempt ${reconnectCount})`
          : "Connecting to Edge Node…"}
      </span>
      {isConnected && (
        <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 font-mono">
          1 Hz
        </span>
      )}
    </div>
  );
}
