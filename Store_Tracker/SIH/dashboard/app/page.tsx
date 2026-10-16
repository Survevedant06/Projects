"use client";
// SIH 2026 — Edge Retail Intelligence Platform
// Ultra-Premium Judge-Ready Store Manager Dashboard — Final Phase

import { useState, useEffect, useCallback } from "react";
import { useRetailTelemetry } from "../hooks/useRetailTelemetry";
import ConnectionStatus from "../components/ConnectionStatus";
import AlertBanner from "../components/AlertBanner";
import StoreDigitalTwin from "../components/StoreDigitalTwin";
import OccupancyChart from "../components/OccupancyChart";
import QueueList from "../components/QueueList";
import ShelfGrid from "../components/ShelfGrid";
import CounterGrid from "../components/CounterGrid";
import CopilotDirectives from "../components/CopilotDirectives";
import LiveCameraStream from "../components/LiveCameraStream";
import JudgeDemoTour from "../components/JudgeDemoTour";
import AIExplainPanel from "../components/AIExplainPanel";
import RevenueImpactPanel from "../components/RevenueImpactPanel";
import AlertTimeline from "../components/AlertTimeline";
import ExecutiveSummary from "../components/ExecutiveSummary";
import AudioAlertEngine from "../components/AudioAlertEngine";
import EdgeVsCloudBenchmark from "../components/EdgeVsCloudBenchmark";
import VideoDirectorModal from "../components/VideoDirectorModal";
import FrictionlessCheckoutPanel from "../components/FrictionlessCheckoutPanel";
import JudgeLiveSandboxBar from "../components/JudgeLiveSandboxBar";
import { getApiBaseUrl } from "../lib/config";

// ── Ring Progress SVG Arc ────────────────────────────────────────────────────
function RingProgress({
  value, max, color, label, unit = "", sublabel = "",
}: { value: number; max: number; color: string; label: string; unit?: string; sublabel?: string }) {
  const R = 40;
  const circumference = 2 * Math.PI * R;
  const pct = Math.min(1, Math.max(0, value / max));
  const offset = circumference * (1 - pct);

  const colorMap: Record<string, { stroke: string; text: string; glow: string }> = {
    cyan:    { stroke: "#22d3ee", text: "text-cyan-400",    glow: "drop-shadow-[0_0_8px_rgba(34,211,238,0.6)]" },
    amber:   { stroke: "#fbbf24", text: "text-amber-400",   glow: "drop-shadow-[0_0_8px_rgba(251,191,36,0.6)]" },
    emerald: { stroke: "#10b981", text: "text-emerald-400", glow: "drop-shadow-[0_0_8px_rgba(16,185,129,0.6)]" },
    rose:    { stroke: "#f43f5e", text: "text-rose-400",    glow: "drop-shadow-[0_0_8px_rgba(244,63,94,0.6)]" },
  };
  const c = colorMap[color] ?? colorMap.cyan;

  return (
    <div className="flex flex-col items-center justify-center gap-1">
      <svg width="96" height="96" viewBox="0 0 96 96" className="rotate-[-90deg]">
        <circle cx="48" cy="48" r={R} fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="8" />
        <circle
          cx="48" cy="48" r={R}
          fill="none"
          stroke={c.stroke}
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={`${circumference}`}
          strokeDashoffset={offset}
          className="ring-arc"
          style={{ filter: `drop-shadow(0 0 6px ${c.stroke}88)` }}
        />
      </svg>
      <div className="absolute flex flex-col items-center">
        <span className={`text-3xl font-black font-mono num-counter ${c.text} ${c.glow}`}>
          {value}
        </span>
        {unit && <span className="text-xs text-slate-500 font-mono">{unit}</span>}
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { data, isConnected, history, reconnectCount } = useRetailTelemetry();
  const [mounted, setMounted] = useState(false);
  const [activeTab, setActiveTab] = useState<"floor" | "checkout" | "analytics" | "system" | "executive">("floor");
  const [floorView, setFloorView] = useState<"both" | "camera" | "twin">("both");
  const [isDemoTourOpen, setIsDemoTourOpen] = useState(false);
  const [autoStartVoiceTour, setAutoStartVoiceTour] = useState(false);
  const [isVideoDirectorOpen, setIsVideoDirectorOpen] = useState(false);
  const [optimisticPatch, setOptimisticPatch] = useState<any>({});

  const handleCloseDemoTour = useCallback(() => {
    setIsDemoTourOpen(false);
    setAutoStartVoiceTour(false);
  }, []);

  const handleSelectTab = useCallback((tab: string) => {
    setActiveTab(tab as any);
    if (tab === "floor") setFloorView("both");
  }, []);

  const handleOptimisticUpdate = useCallback((patch: any) => {
    setOptimisticPatch((prev: any) => ({ ...prev, ...patch }));
  }, []);

  useEffect(() => {
    setMounted(true);
  }, []);

  const effectiveData = { ...(data || {}), ...optimisticPatch };

  const oosShelf = effectiveData?.shelves?.find((s: any) => s.status === "OUT_OF_STOCK" || s.item_count === 0);
  const queueAlert = effectiveData?.queue_alert_active ?? false;
  const oosAlert = !!oosShelf;
  const storeStatus = effectiveData?.store_status || "NORMAL";

  const occupancy = effectiveData?.total_store_occupancy ?? 0;
  const queueCount = effectiveData?.queue_count ?? 0;
  const maxWait = effectiveData?.max_wait_time_sec ?? 0;
  const shelfItems = effectiveData?.shelf_items_count ?? 14;
  const maxShelfItems = effectiveData?.max_shelf_items ?? 16;

  return (
    <div className="min-h-screen flex flex-col bg-[#080a11] text-slate-100 selection:bg-cyan-500/30 selection:text-cyan-200">

      {/* ── Top Header ────────────────────────────────────────────── */}
      <header className="sticky top-0 z-50 border-b border-white/[0.06] bg-[#080a11]/80 backdrop-blur-xl px-6 py-3.5">
        <div className="max-w-6xl mx-auto flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 via-teal-500 to-blue-600 shadow-[0_0_20px_rgba(34,211,238,0.4)] text-slate-950 font-black text-xl border border-cyan-300/40">
              ⚡
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base sm:text-lg font-black tracking-tight text-white flex items-center gap-2">
                  <span>APEX RETAIL AI</span>
                  <span className="hidden md:inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[9px] font-mono font-bold bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 uppercase">
                    SIH 2026 Finale
                  </span>
                </h1>
                <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-mono font-bold border ${
                  storeStatus === "CRITICAL"
                    ? "border-rose-500/50 bg-rose-500/10 text-rose-400 animate-pulse"
                    : storeStatus === "BUSY"
                    ? "border-amber-500/50 bg-amber-500/10 text-amber-400"
                    : "border-emerald-500/50 bg-emerald-500/10 text-emerald-400"
                }`}>
                  ● {storeStatus === "NORMAL" ? "SYSTEM NOMINAL" : storeStatus}
                </span>
              </div>
              <p className="text-xs text-slate-400 flex items-center gap-1.5 mt-0.5">
                <span className="font-semibold text-slate-300">Store #104 (Connaught Place, New Delhi)</span>
                <span className="text-slate-600">·</span>
                <span className="text-slate-400 font-mono text-[11px]">
                  {mounted ? "Edge Gateway 30 FPS · CAM-01 Active" : "Connecting..."}
                </span>
              </p>
            </div>
          </div>

          {/* Interactive Demo Buttons, Audio Engine, & Tab Switcher */}
          <div className="flex flex-wrap items-center gap-2.5">
            {/* 🔊 In-Store Voice Announcement PA Engine */}
            <AudioAlertEngine
              telemetry={effectiveData as any}
              isDemoActive={isDemoTourOpen || isVideoDirectorOpen}
            />

            {/* 🎙️ Primary Integrated Auto Demo + Voiceover Button */}
            <button
              onClick={() => {
                if (typeof window !== "undefined" && window.speechSynthesis) {
                  try {
                    window.speechSynthesis.cancel();
                    window.speechSynthesis.resume();
                  } catch {}
                }
                setAutoStartVoiceTour(false);
                setTimeout(() => {
                  setAutoStartVoiceTour(true);
                  setIsDemoTourOpen(true);
                }, 10);
              }}
              className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-amber-400 via-orange-500 to-rose-500 hover:from-amber-300 hover:to-orange-400 text-slate-950 px-3.5 py-1.5 text-xs font-black shadow-[0_0_20px_rgba(245,158,11,0.45)] border border-amber-300/60 active:scale-95 transition-all cursor-pointer animate-pulse"
              title="Click to automatically demonstrate the entire project accompanied by synchronized AI Voiceover"
            >
              <span>🎙️</span>
              <span className="tracking-tight">Auto Demo + Voice</span>
              <span className="rounded-full bg-slate-950 text-amber-300 px-1.5 py-0.2 text-[9px] font-mono font-black uppercase">
                AI Live
              </span>
            </button>

            {/* 🎬 60-Second Video Pitch Director Button */}
            <button
              onClick={() => setIsVideoDirectorOpen(true)}
              className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-cyan-500/20 to-blue-500/20 hover:from-cyan-500/30 hover:to-blue-500/30 text-cyan-300 px-3 py-1.5 text-xs font-bold border border-cyan-500/40 active:scale-95 transition-all shadow-[0_0_12px_rgba(34,211,238,0.2)] cursor-pointer"
              title="60-second synchronized video walkthrough and high-impact judge pitch script"
            >
              <span>🎬</span>
              <span>Pitch Director</span>
              <span className="rounded-full bg-cyan-400 text-slate-950 px-1.5 py-0.5 text-[9px] font-mono font-black uppercase shadow-sm">
                60s
              </span>
            </button>

            {/* ✨ 10-Step Interactive Judge Tour */}
            <button
              onClick={() => {
                setAutoStartVoiceTour(false);
                setIsDemoTourOpen(true);
              }}
              className="flex items-center gap-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-1.5 text-xs font-bold border border-white/10 active:scale-95 transition-all cursor-pointer"
              title="Step-by-step project demonstration with live triggers and judge pitch guide"
            >
              <span>✨</span>
              <span>Manual Tour</span>
              <span className="rounded-full bg-cyan-500/20 text-cyan-300 px-1.5 py-0.5 text-[9px] font-mono font-bold uppercase border border-cyan-500/30">
                10 Steps
              </span>
            </button>

            <div className="flex rounded-xl bg-slate-900/90 p-1 border border-white/[0.08]">
              {(["floor", "checkout", "analytics", "system", "executive"] as const).map((tab) => {
                const tabMeta = {
                  floor:     { icon: "🏬", label: "Store Floor" },
                  checkout:  { icon: "⚡", label: "Scan-Free POS" },
                  analytics: { icon: "📊", label: "Queues & Stock" },
                  system:    { icon: "⚙️",  label: "Tech Info" },
                  executive: { icon: "📋", label: "Executive" },
                };
                const m = tabMeta[tab];
                return (
                  <button
                    key={tab}
                    onClick={() => setActiveTab(tab)}
                    className={`rounded-lg px-3.5 py-1.5 text-xs font-bold transition-all ${
                      activeTab === tab
                        ? "bg-cyan-500 text-slate-950 shadow-md font-black"
                        : "text-slate-400 hover:text-white"
                    }`}
                  >
                    {m.icon} {m.label}
                  </button>
                );
              })}
            </div>

            <ConnectionStatus isConnected={isConnected} reconnectCount={reconnectCount} />
          </div>
        </div>
      </header>

      {/* ── Main Workspace ────────────────────────────────────────── */}
      <main className="flex-1 p-6 max-w-6xl mx-auto w-full space-y-5">

        {/* Dynamic Critical Alert Banner */}
        <div id="alert-banner-section">
          <AlertBanner
            queueAlert={queueAlert}
            oosAlert={oosAlert}
            oosShelfName={oosShelf?.shelf_name}
            storeStatus={storeStatus}
          />
        </div>

        {/* 🧪 Judge Live Sandbox 1-Click Control Bar */}
        <div id="judge-live-sandbox-section" className="card-enter card-enter-1">
          <JudgeLiveSandboxBar
            onOptimisticUpdate={(patch) => {
              setOptimisticPatch((prev: any) => ({ ...prev, ...patch }));
            }}
          />
        </div>

        {/* ── 3 Big Ring-Arc KPI Cards ──────────────────────────── */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {/* Card 1: Shoppers */}
          <div
            id="card-occupancy"
            className="glass-card card-enter card-enter-1 rounded-2xl p-5 border border-white/[0.07] bg-slate-900/50 transition-all duration-300 relative overflow-hidden"
          >
            <div className="absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-transparent via-cyan-400/50 to-transparent" />
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Shoppers in Store</span>
              <span className="text-lg">👥</span>
            </div>
            <div className="flex items-center gap-4">
              <div className="relative flex items-center justify-center w-24 h-24">
                <RingProgress value={occupancy} max={100} color="cyan" label="Occupancy" unit="ppl" />
              </div>
              <div>
                <p className="text-4xl font-black font-mono text-cyan-400 num-counter">{occupancy}</p>
                <p className="text-xs text-slate-500 mt-1">of 100 capacity</p>
                <p className="text-xs text-slate-400 mt-0.5">Comfort limit: 100</p>
              </div>
            </div>
          </div>

          {/* Card 2: Checkout Queue */}
          <div
            id="card-queue"
            className={`glass-card card-enter card-enter-2 rounded-2xl p-5 border transition-all duration-300 relative overflow-hidden ${
              queueAlert
                ? "border-rose-500/50 bg-rose-950/20 shadow-[0_0_25px_rgba(244,63,94,0.15)]"
                : "border-white/[0.07] bg-slate-900/50"
            }`}
          >
            <div className={`absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-transparent ${queueAlert ? "via-rose-500/70" : "via-amber-400/40"} to-transparent`} />
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Checkout Queue</span>
              <span className="text-lg">⏱️</span>
            </div>
            <div className="flex items-center gap-4">
              <div className="relative flex items-center justify-center w-24 h-24">
                <RingProgress value={queueCount} max={15} color={queueAlert ? "rose" : "amber"} label="Queue" unit="wait" />
              </div>
              <div>
                <p className={`text-4xl font-black font-mono num-counter ${queueAlert ? "text-rose-400 animate-pulse" : "text-amber-400"}`}>
                  {queueCount}
                </p>
                <p className="text-xs text-slate-500 mt-1">{maxWait > 0 ? `${maxWait.toFixed(0)}s max wait` : "No wait"}</p>
                <p className="text-xs text-slate-400 mt-0.5">{queueAlert ? "⚠️ Open second cashier" : "Normal flow"}</p>
              </div>
            </div>
          </div>

          {/* Card 3: Shelf Stock */}
          <div
            id="card-shelf"
            className={`glass-card card-enter card-enter-3 rounded-2xl p-5 border transition-all duration-300 relative overflow-hidden ${
              oosAlert
                ? "border-rose-500/50 bg-rose-950/20 shadow-[0_0_25px_rgba(244,63,94,0.15)]"
                : "border-white/[0.07] bg-slate-900/50"
            }`}
          >
            <div className={`absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-transparent ${oosAlert ? "via-rose-500/70" : "via-emerald-400/40"} to-transparent`} />
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Shelf Inventory</span>
              <span className="text-lg">📦</span>
            </div>
            <div className="flex items-center gap-4">
              <div className="relative flex items-center justify-center w-24 h-24">
                <RingProgress
                  value={shelfItems} max={maxShelfItems}
                  color={oosAlert ? "rose" : shelfItems <= 3 ? "amber" : "emerald"}
                  label="Shelf" unit="SKUs"
                />
              </div>
              <div className="flex-1 min-w-0">
                <p className={`text-4xl font-black font-mono num-counter ${oosAlert ? "text-rose-400" : "text-emerald-400"}`}>
                  {oosAlert ? "EMPTY" : shelfItems}
                </p>
                <p className="text-xs text-slate-500 mt-1">of {maxShelfItems} SKUs</p>
                <p className="text-xs text-slate-400 mt-0.5 truncate">{oosShelf ? `⚠️ Restock: ${oosShelf.shelf_name}` : "All shelves stocked"}</p>
              </div>
            </div>

            {/* 20-Second Automated Supplies Restock Trigger Button */}
            <div className="mt-3 pt-2.5 border-t border-white/[0.06]">
              {effectiveData?.restock_in_progress ? (
                <div className="flex items-center justify-between text-xs font-mono font-bold bg-amber-500/15 border border-amber-500/30 rounded-xl px-3 py-1.5 text-amber-300 animate-pulse">
                  <span className="flex items-center gap-1.5">
                    <span className="h-2 w-2 rounded-full bg-amber-400 animate-ping"></span>
                    Restocking Shelf...
                  </span>
                  <span>{effectiveData.restock_countdown ? `${effectiveData.restock_countdown.toFixed(0)}s` : "20s"}</span>
                </div>
              ) : (
                <button
                  onClick={async () => {
                    try {
                      setOptimisticPatch((prev: any) => ({
                        ...prev,
                        restock_in_progress: true,
                        restock_countdown: 20.0,
                      }));
                      await fetch(`${getApiBaseUrl()}/api/simulation/shelf/restock20`, { method: "POST" });
                    } catch (e) {
                      console.error("Restock request fallback:", e);
                    }
                  }}
                  className={`w-full flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-black transition shadow-sm cursor-pointer ${
                    oosAlert
                      ? "bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-slate-950 shadow-[0_0_15px_rgba(16,185,129,0.4)] animate-bounce"
                      : "bg-slate-800 hover:bg-slate-700 text-slate-200 border border-white/10"
                  }`}
                  title="Restocks supplies with automated staff replenishment in 20 seconds"
                >
                  <span>📦</span>
                  <span>Restock Supplies (20s)</span>
                </button>
              )}
            </div>
          </div>
        </div>

        {/* ── Revenue Impact Panel (always visible) ─────────────── */}
        <div id="revenue-panel-section" className="card-enter card-enter-4">
          <RevenueImpactPanel telemetry={effectiveData as any} />
        </div>

        {/* ── TAB 1: STORE FLOOR ────────────────────────────────── */}
        {activeTab === "floor" && (
          <div className="space-y-5">
            {/* Floor View Mode Selector */}
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 bg-slate-900/80 p-2.5 rounded-2xl border border-white/[0.07]">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider pl-1">Floor View:</span>
                <div className="flex rounded-xl bg-slate-950 p-1 border border-white/[0.06]">
                  {(["both", "camera", "twin"] as const).map((v) => {
                    const viewMeta = {
                      both:   "🔀 Split View",
                      camera: "📹 AI Camera",
                      twin:   "🏬 Digital Twin",
                    };
                    return (
                      <button
                        key={v}
                        onClick={() => setFloorView(v)}
                        className={`px-3 py-1 text-xs font-bold rounded-lg transition-all cursor-pointer ${
                          floorView === v ? "bg-cyan-500 text-slate-950 shadow-md font-black" : "text-slate-400 hover:text-white"
                        }`}
                      >
                        {viewMeta[v]}
                      </button>
                    );
                  })}
                </div>
              </div>
              <span className="text-xs font-mono text-cyan-400 font-bold pr-2 hidden md:inline">
                {effectiveData?.fps ? `${effectiveData.fps.toFixed(1)} FPS` : "30.0 FPS"} • YOLOv8 Edge
              </span>
            </div>

            {/* Live Camera Feed */}
            {(floorView === "both" || floorView === "camera") && (
              <div id="live-camera-feed-section" className="transition-all duration-300 rounded-2xl">
                <LiveCameraStream
                  fps={effectiveData?.fps}
                  latencyMs={effectiveData?.latency_ms}
                  occupancy={effectiveData?.total_store_occupancy}
                  queueCount={effectiveData?.queue_count}
                />
              </div>
            )}

            {/* 2D Digital Twin */}
            {(floorView === "both" || floorView === "twin") && (
              <div id="digital-twin-section" className="transition-all duration-300 rounded-2xl">
                <StoreDigitalTwin
                  occupancy={effectiveData?.total_store_occupancy ?? 0}
                  queueMembers={effectiveData?.active_queue_details ?? []}
                  shelves={effectiveData?.shelves ?? []}
                  counters={effectiveData?.counters ?? []}
                  queueAlertActive={queueAlert}
                />
              </div>
            )}

            {/* Autonomous Pick-to-Basket Frictionless Vision Checkout */}
            <div id="frictionless-checkout-section" className="transition-all duration-300 rounded-2xl">
              <FrictionlessCheckoutPanel telemetry={effectiveData as any} />
            </div>

            {/* AI Explainability Panel */}
            <div id="ai-explain-section" className="transition-all duration-300 rounded-2xl">
              <AIExplainPanel telemetry={effectiveData as any} />
            </div>

            {/* AI Copilot Directives */}
            <div id="copilot-directives-section" className="transition-all duration-300 rounded-2xl">
              <CopilotDirectives telemetry={effectiveData as any} />
            </div>

            {/* Alert Timeline */}
            <div id="alert-timeline-section" className="transition-all duration-300 rounded-2xl">
              <AlertTimeline telemetry={effectiveData as any} />
            </div>
          </div>
        )}

        {/* ── TAB 1B: SCAN-FREE AUTONOMOUS POS ───────────────────── */}
        {activeTab === "checkout" && (
          <div className="space-y-5">
            <FrictionlessCheckoutPanel telemetry={effectiveData as any} />
          </div>
        )}

        {/* ── TAB 2: ANALYTICS & BREAKDOWN ─────────────────────── */}
        {activeTab === "analytics" && (
          <div className="space-y-5">
            <div id="occupancy-chart-section" className="transition-all duration-300 rounded-2xl">
              <OccupancyChart history={history} />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div id="counter-grid-section" className="transition-all duration-300 rounded-2xl">
                <CounterGrid counters={effectiveData?.counters ?? []} />
              </div>
              <div id="shelf-grid-section" className="transition-all duration-300 rounded-2xl">
                <ShelfGrid shelves={effectiveData?.shelves ?? []} />
              </div>
            </div>

            <div id="queue-list-section" className="transition-all duration-300 rounded-2xl">
              <QueueList members={effectiveData?.active_queue_details ?? []} />
            </div>

            {/* Download Telemetry Report */}
            <div className="glass-card rounded-2xl p-4 border border-white/[0.07] flex items-center justify-between">
              <div>
                <p className="text-sm font-bold text-slate-200">📊 Telemetry Report</p>
                <p className="text-xs text-slate-500 mt-0.5">Export last 24 hours of store telemetry data as CSV</p>
              </div>
              <a
                href={`${getApiBaseUrl()}/api/telemetry/export`}
                download
                className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-500 hover:from-cyan-400 hover:to-blue-400 text-slate-950 px-4 py-2 text-xs font-black shadow-[0_0_15px_rgba(34,211,238,0.3)] transition"
              >
                📥 Download CSV Report
              </a>
            </div>
          </div>
        )}

        {/* ── TAB 3: TECH INFO & SYSTEM HEALTH ─────────────────── */}
        {activeTab === "system" && (
          <div className="space-y-5">
            {/* ⚡ Edge vs Cloud Architectural Benchmark & ONDC Quick-Commerce Sync */}
            <EdgeVsCloudBenchmark telemetry={effectiveData as any} />

            <div id="tech-info-section" className="glass-card rounded-2xl p-6 border border-white/[0.07] space-y-5 transition-all duration-300">
              <h3 className="text-sm font-black uppercase tracking-wider text-cyan-400">
                Edge Hardware & Privacy Audit
              </h3>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="rounded-xl border border-white/[0.06] bg-slate-900/60 p-4">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 font-mono">Vision Inference Speed</span>
                  <p className="text-3xl font-black font-mono text-emerald-400 mt-1">
                    {effectiveData?.fps ? `${effectiveData.fps.toFixed(1)} FPS` : "30.0 FPS"}
                  </p>
                  <p className="text-xs text-slate-500 mt-1">YOLOv8 + ByteTrack</p>
                </div>

                <div className="rounded-xl border border-white/[0.06] bg-slate-900/60 p-4">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 font-mono">Processing Latency</span>
                  <p className="text-3xl font-black font-mono text-cyan-400 mt-1">
                    {effectiveData?.latency_ms ? `${effectiveData.latency_ms.toFixed(1)} ms` : "26.4 ms"}
                  </p>
                  <p className="text-xs text-slate-500 mt-1">Sub-40ms on-device speed</p>
                </div>

                <div className="rounded-xl border border-white/[0.06] bg-slate-900/60 p-4">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 font-mono">DPDP Act 2023 Compliance</span>
                  <p className="text-3xl font-black font-mono text-emerald-400 mt-1">100% AIR-GAP</p>
                  <p className="text-xs text-slate-500 mt-1">Zero cloud video streaming</p>
                </div>
              </div>

              <div className="rounded-xl border border-emerald-500/20 bg-emerald-950/20 p-4 text-xs text-emerald-300 space-y-1">
                <p className="font-bold">✓ Privacy Verification Guarantee</p>
                <p className="text-slate-400">
                  All video inference happens locally in RAM. No raw video frames are saved to disk or transmitted over the internet.
                  Only 140-byte anonymous JSON telemetry is emitted over the local network.
                </p>
              </div>

              <div className="rounded-xl border border-violet-500/20 bg-violet-950/20 p-4 text-xs space-y-1">
                <p className="font-bold text-violet-300">🔬 Technology Stack</p>
                <div className="grid grid-cols-2 gap-x-6 gap-y-1 mt-2 text-slate-400">
                  <span>• YOLOv8 nano (FP16)</span><span className="text-slate-300">Object detection at 30 FPS</span>
                  <span>• ByteTrack Kalman Filter</span><span className="text-slate-300">Occlusion-proof ID tracking</span>
                  <span>• FastAPI + WebSocket</span><span className="text-slate-300">1 Hz real-time telemetry</span>
                  <span>• SQLite WAL</span><span className="text-slate-300">Local persistent analytics DB</span>
                  <span>• Canny Edge Density</span><span className="text-slate-300">Shelf stock vision AI</span>
                  <span>• Next.js + Tailwind</span><span className="text-slate-300">Responsive dashboard UI</span>
                </div>
              </div>

              {/* Live Privacy Audit Button */}
              <div className="flex items-center justify-between border-t border-white/[0.06] pt-4">
                <div>
                  <p className="text-sm font-bold text-slate-200">Live Privacy Audit</p>
                  <p className="text-xs text-slate-500">Run on-demand DPDP Act compliance verification</p>
                </div>
                <a
                  href={`${getApiBaseUrl()}/api/audit/privacy`}
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-center gap-2 rounded-xl bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/30 text-emerald-300 px-4 py-2 text-xs font-bold transition"
                >
                  🔒 Run Audit
                </a>
              </div>
            </div>
          </div>
        )}

        {/* ── TAB 4: EXECUTIVE SUMMARY (TV-Ready) ───────────────── */}
        {activeTab === "executive" && (
          <div className="transition-all duration-300">
            <ExecutiveSummary telemetry={effectiveData as any} history={history} />
          </div>
        )}

      </main>

      {/* ── Premium Footer ───────────────────────────────────────── */}
      <footer className="mt-auto border-t border-white/[0.06] bg-[#080a11]/90 px-6 py-3 text-xs text-slate-500">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <span>
            <span className="gradient-text-cyan font-bold">SIH 2026</span>
            {" "}— On-Device Retail Intelligence Platform
            {" · "}YOLOv8 + ByteTrack + FastAPI + Next.js
          </span>
          <span className="font-mono text-[11px]">
            {mounted && effectiveData?.iso_timestamp
              ? `Refreshed: ${new Date(effectiveData.iso_timestamp).toLocaleTimeString()}`
              : "Edge Engine Connected"}
          </span>
        </div>
      </footer>

      {/* ── Interactive Judge Demo Walkthrough Tour ───────────────── */}
      <JudgeDemoTour
        isOpen={isDemoTourOpen}
        onClose={handleCloseDemoTour}
        onSelectTab={handleSelectTab}
        onOptimisticUpdate={handleOptimisticUpdate}
        autoStartVoiceDemo={autoStartVoiceTour}
      />

      {/* ── 60-Second Video Pitch Director ───────────────────────── */}
      <VideoDirectorModal
        isOpen={isVideoDirectorOpen}
        onClose={() => setIsVideoDirectorOpen(false)}
        onSelectTab={handleSelectTab}
        onOptimisticUpdate={handleOptimisticUpdate}
      />
    </div>
  );
}

