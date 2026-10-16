"use client";
// SIH 2026 — Edge Retail Intelligence Platform
// Alert Timeline — Closed-loop audit trail: Detection -> AI Action -> Resolution

import { useState, useEffect, useRef } from "react";
import { RetailTelemetry } from "../types/retail";

interface Props {
  telemetry: RetailTelemetry | null;
}

interface TimelineEvent {
  id: string;
  ts: string;
  type: "ALERT" | "AI_ACTION" | "RESOLVED" | "INFO";
  message: string;
  sub?: string;
}

const EVENT_CONFIG = {
  ALERT:     { dot: "bg-rose-500 animate-pulse",    badge: "text-rose-400",    icon: "🔴", label: "ALERT" },
  AI_ACTION: { dot: "bg-violet-400",                badge: "text-violet-400",  icon: "🤖", label: "AI" },
  RESOLVED:  { dot: "bg-emerald-400",               badge: "text-emerald-400", icon: "✅", label: "RESOLVED" },
  INFO:      { dot: "bg-cyan-400",                  badge: "text-cyan-400",    icon: "ℹ️", label: "INFO" },
};

function timeNow() {
  const d = new Date();
  return `${d.getHours().toString().padStart(2,"0")}:${d.getMinutes().toString().padStart(2,"0")}:${d.getSeconds().toString().padStart(2,"0")}`;
}

export default function AlertTimeline({ telemetry }: Props) {
  const [mounted, setMounted] = useState(false);
  const [events, setEvents] = useState<TimelineEvent[]>([]);
  const [isOpen, setIsOpen] = useState(true);
  const prevRef = useRef<RetailTelemetry | null>(null);
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMounted(true);
    setEvents([
      { id: "boot", ts: timeNow(), type: "INFO", message: "Edge Retail Intelligence Platform started", sub: "YOLOv8 + ByteTrack active on-device" },
    ]);
  }, []);

  useEffect(() => {
    if (!mounted || !telemetry) return;
    const prev = prevRef.current;
    const newEvents: TimelineEvent[] = [];
    const ts = timeNow();

    // Queue alert transitions
    if (telemetry.queue_alert_active && !prev?.queue_alert_active) {
      newEvents.push({
        id: `q_alert_${Date.now()}`, ts, type: "ALERT",
        message: `QUEUE_BOTTLENECK: ${telemetry.queue_count} customers waiting`,
        sub: `Avg wait: ${telemetry.max_wait_time_sec?.toFixed(0)}s — exceeds 60s SLA`,
      });
      newEvents.push({
        id: `ai_q_${Date.now()}`, ts, type: "AI_ACTION",
        message: "AI Recommended: Open Cashier 02 (Express Lane)",
        sub: `Confidence: ${Math.min(99, 72 + (telemetry.queue_count ?? 0) * 3)}% — Action queued`,
      });
    }
    if (!telemetry.queue_alert_active && prev?.queue_alert_active) {
      newEvents.push({
        id: `q_ok_${Date.now()}`, ts, type: "RESOLVED",
        message: "Queue bottleneck resolved",
        sub: `Wait time dropped to ${telemetry.max_wait_time_sec?.toFixed(0)}s`,
      });
    }

    // Shelf OOS transitions
    const prevOOS = prev?.shelves?.some(s => s.status === "OUT_OF_STOCK") ?? false;
    const currOOS = telemetry.shelves?.some(s => s.status === "OUT_OF_STOCK") ?? false;
    if (currOOS && !prevOOS) {
      const shelf = telemetry.shelves?.find(s => s.status === "OUT_OF_STOCK");
      newEvents.push({
        id: `oos_${Date.now()}`, ts, type: "ALERT",
        message: `SHELF_OOS: ${shelf?.shelf_name ?? "Shelf"} is empty`,
        sub: "Canny edge-density: 0 SKUs detected on rack",
      });
      newEvents.push({
        id: `ai_s_${Date.now()}`, ts, type: "AI_ACTION",
        message: "AI Recommended: Dispatch restock crew",
        sub: "Estimated OOS revenue loss: Rs.1,800/hr",
      });
    }
    if (!currOOS && prevOOS) {
      newEvents.push({
        id: `s_ok_${Date.now()}`, ts, type: "RESOLVED",
        message: "Shelf restocked — OOS alert cleared",
        sub: "Revenue loss stopped. Inventory nominal.",
      });
    }

    // Store status change
    if (telemetry.store_status === "CRITICAL" && prev?.store_status !== "CRITICAL") {
      newEvents.push({
        id: `crit_${Date.now()}`, ts, type: "ALERT",
        message: "STORE_CRITICAL: Multiple simultaneous alerts",
        sub: "All AI recommendations active. Immediate action required.",
      });
    }
    if (telemetry.store_status === "NORMAL" && prev?.store_status && prev.store_status !== "NORMAL") {
      newEvents.push({
        id: `norm_${Date.now()}`, ts, type: "RESOLVED",
        message: "Store returned to NORMAL operating status",
        sub: "All metrics within thresholds",
      });
    }

    if (newEvents.length > 0) {
      setEvents(prev => {
        const updated = [...newEvents.reverse(), ...prev].slice(0, 50);
        return updated;
      });
      // Auto-scroll to top
      setTimeout(() => {
        if (listRef.current) listRef.current.scrollTop = 0;
      }, 50);
    }

    prevRef.current = telemetry;
  }, [telemetry]);

  const alertCount = events.filter(e => e.type === "ALERT").length;

  if (!mounted) {
    return (
      <div className="glass-card relative overflow-hidden rounded-2xl p-4">
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-amber-500/10 text-amber-400 text-xs border border-amber-500/20">
            🔔
          </span>
          <span className="text-xs font-black tracking-[0.15em] uppercase text-slate-300">
            Alert Timeline
          </span>
        </div>
      </div>
    );
  }

  return (
    <div className="glass-card relative overflow-hidden rounded-2xl">
      <div className="absolute inset-x-0 top-0 h-[1px] bg-gradient-to-r from-transparent via-amber-400/40 to-transparent" />

      {/* Header */}
      <div
        className="flex items-center justify-between p-4 cursor-pointer select-none"
        onClick={() => setIsOpen(v => !v)}
      >
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-amber-500/10 text-amber-400 text-xs border border-amber-500/20">
            🔔
          </span>
          <span className="text-xs font-black tracking-[0.15em] uppercase text-slate-300">
            Alert Timeline
          </span>
          {alertCount > 0 && (
            <span className="rounded-full bg-rose-500/20 text-rose-300 border border-rose-500/30 px-2 py-0.5 text-[10px] font-mono font-bold animate-pulse">
              {alertCount} alerts
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono text-slate-500">{events.length} events</span>
          <span className="text-slate-400 text-xs">{isOpen ? "▲" : "▼"}</span>
        </div>
      </div>

      {/* Timeline List */}
      {isOpen && (
        <div
          ref={listRef}
          className="custom-scroll overflow-y-auto max-h-64 px-4 pb-4 space-y-2"
        >
          {events.map((evt, i) => {
            const cfg = EVENT_CONFIG[evt.type];
            return (
              <div key={evt.id} className="alert-row-enter flex items-start gap-2.5" style={{ animationDelay: `${i * 20}ms` }}>
                {/* Timeline dot & line */}
                <div className="flex flex-col items-center shrink-0 pt-1">
                  <span className={`h-2 w-2 rounded-full ${cfg.dot}`} />
                  {i < events.length - 1 && (
                    <div className="w-px flex-1 bg-white/[0.06] mt-1" style={{ minHeight: "16px" }} />
                  )}
                </div>

                {/* Event content */}
                <div className="min-w-0 flex-1 pb-2">
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <span suppressHydrationWarning className="text-[9px] font-mono text-slate-500">{evt.ts}</span>
                    <span className={`text-[9px] font-mono font-bold ${cfg.badge}`}>[{cfg.label}]</span>
                  </div>
                  <p className="text-xs font-semibold text-slate-100 mt-0.5 leading-tight">{evt.message}</p>
                  {evt.sub && <p className="text-[11px] text-slate-500 mt-0.5">{evt.sub}</p>}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
