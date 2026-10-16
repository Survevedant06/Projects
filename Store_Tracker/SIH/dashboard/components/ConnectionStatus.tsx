"use client";
// SIH 2026 — Cyber Obsidian Connection Indicator

interface Props {
  isConnected: boolean;
  reconnectCount: number;
}

export default function ConnectionStatus({ isConnected, reconnectCount }: Props) {
  return (
    <div className="flex items-center gap-2.5 rounded-full border border-white/[0.08] bg-slate-900/80 px-3.5 py-1.5 backdrop-blur-md shadow-inner">
      {/* Radar pulse beacon */}
      <span className="relative flex h-2.5 w-2.5">
        {isConnected ? (
          <>
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
            <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-emerald-500" />
          </>
        ) : (
          <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-rose-500 animate-pulse" />
        )}
      </span>

      <span className="text-xs font-bold tracking-wider uppercase text-slate-300">
        {isConnected ? (
          <span className="text-emerald-400">EDGE ACTIVE</span>
        ) : reconnectCount > 0 ? (
          <span className="text-amber-400">RETRY #{reconnectCount}</span>
        ) : (
          <span className="text-rose-400">CONNECTING...</span>
        )}
      </span>

      {isConnected && (
        <span className="border-l border-white/[0.1] pl-2 text-[10px] font-mono font-semibold text-cyan-400">
          WS 1Hz
        </span>
      )}
    </div>
  );
}
