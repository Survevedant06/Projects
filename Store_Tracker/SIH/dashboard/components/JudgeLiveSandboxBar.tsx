"use client";

import React, { useState } from "react";
import { getApiBaseUrl } from "../lib/config";

interface SandboxBarProps {
  onOptimisticUpdate?: (patch: any) => void;
}

export default function JudgeLiveSandboxBar({ onOptimisticUpdate }: SandboxBarProps) {
  const [isOpen, setIsOpen] = useState(true);
  const [activeAction, setActiveAction] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const triggerAction = async (
    name: string,
    endpoint: string,
    optimisticPatch: any,
    feedbackText: string
  ) => {
    try {
      setActiveAction(name);
      if (onOptimisticUpdate) {
        onOptimisticUpdate(optimisticPatch);
      }
      setFeedback(feedbackText);
      const baseUrl = getApiBaseUrl();
      await fetch(`${baseUrl}${endpoint}`, { method: "POST" });
      setTimeout(() => {
        setFeedback(null);
        setActiveAction(null);
      }, 3500);
    } catch (err) {
      console.error("Sandbox trigger error:", err);
      setActiveAction(null);
    }
  };

  return (
    <div className="glass-card rounded-2xl border border-cyan-500/25 bg-slate-950/70 p-3 shadow-[0_4px_25px_rgba(0,0,0,0.5)] transition-all relative overflow-hidden">
      <div className="absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-transparent via-cyan-400/80 to-transparent" />

      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        {/* Title / Badge */}
        <div className="flex items-center gap-2.5">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-cyan-500/20 text-cyan-300 font-black text-sm border border-cyan-500/30">
            🧪
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-black uppercase tracking-wider text-slate-200">
                Judge Live Sandbox
              </span>
              <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[9px] font-mono font-bold text-emerald-400 border border-emerald-500/30">
                1-Click Triggers
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              Test instant edge inference, audio chime, and cashier re-allocation live:
            </p>
          </div>
        </div>

        {/* 1-Click Action Buttons */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Button 1: Shopper Surge */}
          <button
            onClick={() =>
              triggerAction(
                "surge",
                "/api/simulation/crowd/surge?delta=10",
                { total_store_occupancy: 15, store_status: "BUSY" },
                "⚡ Shopper surge (+10) injected into store floor"
              )
            }
            disabled={activeAction !== null}
            className="flex items-center gap-1.5 rounded-xl bg-slate-900 hover:bg-cyan-950/60 border border-white/10 hover:border-cyan-500/40 text-slate-200 hover:text-cyan-300 px-3 py-1.5 text-xs font-bold transition active:scale-95 cursor-pointer disabled:opacity-50"
            title="Simulate 10 shoppers entering the store simultaneously"
          >
            <span>👥</span>
            <span>+10 Shoppers</span>
          </button>

          {/* Button 2: Queue Bottleneck */}
          <button
            onClick={() =>
              triggerAction(
                "queue",
                "/api/simulation/queue/surge?delta=5",
                { queue_count: 5, max_wait_time_sec: 75.0, queue_alert_active: true, store_status: "CRITICAL" },
                "⚠️ Queue threshold exceeded at Counter 1 (>60s wait)"
              )
            }
            disabled={activeAction !== null}
            className="flex items-center gap-1.5 rounded-xl bg-slate-900 hover:bg-amber-950/60 border border-white/10 hover:border-amber-500/40 text-slate-200 hover:text-amber-300 px-3 py-1.5 text-xs font-bold transition active:scale-95 cursor-pointer disabled:opacity-50"
            title="Simulate checkout queue exceeding SLA, triggering PA announcement"
          >
            <span>⏱️</span>
            <span>Congest Queue</span>
          </button>

          {/* Button 3: Shelf Deplete */}
          <button
            onClick={() =>
              triggerAction(
                "deplete",
                "/api/simulation/shelf/deplete",
                { shelf_items_count: 0, store_status: "CRITICAL" },
                "📦 Shelf emptied! Shoppers halt in WAITING_RESTOCK state"
              )
            }
            disabled={activeAction !== null}
            className="flex items-center gap-1.5 rounded-xl bg-slate-900 hover:bg-rose-950/60 border border-white/10 hover:border-rose-500/40 text-slate-200 hover:text-rose-300 px-3 py-1.5 text-xs font-bold transition active:scale-95 cursor-pointer disabled:opacity-50"
            title="Simulate shelf going out of stock"
          >
            <span>📦</span>
            <span>Empty Shelf</span>
          </button>

          {/* Button 4: Open Counter 2 */}
          <button
            onClick={() =>
              triggerAction(
                "counter2",
                "/api/simulation/counter/open3",
                { queue_count: 1, max_wait_time_sec: 18.0, queue_alert_active: false, store_status: "NORMAL" },
                "🟢 Cashier 2 opened! Queue load-balanced in 12 seconds"
              )
            }
            disabled={activeAction !== null}
            className="flex items-center gap-1.5 rounded-xl bg-slate-900 hover:bg-emerald-950/60 border border-white/10 hover:border-emerald-500/40 text-slate-200 hover:text-emerald-300 px-3 py-1.5 text-xs font-bold transition active:scale-95 cursor-pointer disabled:opacity-50"
            title="Open standby counter to resolve congestion"
          >
            <span>🟢</span>
            <span>Open Cashier 2</span>
          </button>

          {/* Button 5: Reset All */}
          <button
            onClick={() =>
              triggerAction(
                "reset",
                "/api/simulation/reset",
                { total_store_occupancy: 5, queue_count: 1, max_wait_time_sec: 15.0, queue_alert_active: false, shelf_items_count: 14, store_status: "NORMAL" },
                "🔄 Store floor reset to nominal baseline state"
              )
            }
            disabled={activeAction !== null}
            className="flex items-center gap-1.5 rounded-xl bg-slate-900/80 hover:bg-slate-800 border border-white/10 text-slate-400 hover:text-white px-2.5 py-1.5 text-xs font-bold transition active:scale-95 cursor-pointer disabled:opacity-50"
            title="Reset store floor simulation to baseline"
          >
            <span>🔄</span>
            <span>Reset</span>
          </button>
        </div>
      </div>

      {/* Live Feedback Notification Banner */}
      {feedback && (
        <div className="mt-2.5 flex items-center justify-between rounded-xl bg-cyan-950/40 border border-cyan-500/30 px-3 py-1.5 text-xs text-cyan-200 animate-fade-in font-mono">
          <div className="flex items-center gap-2">
            <span className="animate-spin text-cyan-400">⚡</span>
            <span>{feedback}</span>
          </div>
          <span className="text-[10px] text-cyan-400/80 font-bold">Edge Telemetry Synced</span>
        </div>
      )}
    </div>
  );
}
