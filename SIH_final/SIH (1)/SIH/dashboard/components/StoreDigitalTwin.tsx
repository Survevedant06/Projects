"use client";
// SIH 2026 — 2D Store Digital Twin (Interactive Spatial Floorplan)
// Matches spatial coordinates from config.json:
// Queue Zone: [0.15, 0.30] -> [0.55, 0.85]
// Shelf Zone: [0.65, 0.20] -> [0.90, 0.65]

import { useState } from "react";
import { QueueMember, ShelfStatus, CounterStatus } from "../types/retail";

interface Props {
  occupancy: number;
  queueMembers: QueueMember[];
  shelves: ShelfStatus[];
  counters?: CounterStatus[];
  queueAlertActive?: boolean;
}

export default function StoreDigitalTwin({
  occupancy,
  queueMembers,
  shelves,
  counters = [],
  queueAlertActive = false,
}: Props) {
  const [hoveredZone, setHoveredZone] = useState<string | null>(null);
  const [showHeatmap, setShowHeatmap] = useState(false);

  const aisle1 = shelves.find((s) => s.shelf_id === "Aisle_1_Snacks") || shelves[0];
  const isShelfOOS = aisle1?.status === "OUT_OF_STOCK";
  const isShelfLow = aisle1?.status === "LOW_STOCK";

  // Calculate dynamic dots for queue
  const queueCount = queueMembers.length;

  return (
    <div className="glass-card relative flex flex-col overflow-hidden rounded-2xl p-6">
      {/* Top highlight glow */}
      <div className="absolute inset-x-0 top-0 h-[1px] bg-gradient-to-r from-transparent via-cyan-400/50 to-transparent" />

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-xs font-black uppercase tracking-[0.18em] text-slate-400">
              2D Store Digital Twin & Spatial Radar
            </h3>
            <span className="rounded-full bg-cyan-500/10 px-2 py-0.5 text-[10px] font-mono font-bold text-cyan-400 border border-cyan-500/25">
              Live Spatial Mesh
            </span>
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">
            Calibrated polygon zones matching on-device camera perspective
          </p>
        </div>

        {/* Legend & Heatmap Toggle */}
        <div className="flex flex-wrap items-center gap-3 text-[11px] font-mono">
          <button
            onClick={() => setShowHeatmap(!showHeatmap)}
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-xs font-bold transition-all cursor-pointer ${
              showHeatmap
                ? "bg-rose-500/20 text-rose-300 border-rose-500/50 shadow-[0_0_12px_rgba(244,63,94,0.4)]"
                : "bg-slate-800 text-slate-400 border-white/10 hover:text-white"
            }`}
          >
            <span>{showHeatmap ? "🔥" : "🌡️"}</span>
            <span>{showHeatmap ? "Heatmap ON" : "Heatmap OFF"}</span>
          </button>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="h-2 w-2 rounded-full bg-cyan-400" /> Checkout
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span
              className={`h-2 w-2 rounded-full ${
                isShelfOOS ? "bg-rose-500 animate-ping" : isShelfLow ? "bg-amber-400" : "bg-emerald-400"
              }`}
            />
            Aisle Shelves
          </span>
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="h-2 w-2 rounded-full bg-indigo-400" /> Browsing Floor
          </span>
        </div>
      </div>

      {/* ── Floorplan SVG Canvas ─────────────────────────── */}
      <div className="relative w-full aspect-[16/9] max-h-[360px] rounded-xl border border-white/[0.06] bg-slate-950/90 overflow-hidden shadow-inner">
        <svg
          viewBox="0 0 1000 562"
          className="w-full h-full select-none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <defs>
            {/* Grid Pattern */}
            <pattern id="twinGrid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M 40 0 L 0 0 0 40" fill="none" stroke="rgba(255,255,255,0.025)" strokeWidth="1" />
            </pattern>

            {/* Heatmap Radial Gradients */}
            <radialGradient id="heatQueueGrad" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#f43f5e" stopOpacity={queueCount >= 4 ? "0.65" : "0.35"} />
              <stop offset="50%" stopColor="#fbbf24" stopOpacity="0.2" />
              <stop offset="100%" stopColor="#22d3ee" stopOpacity="0" />
            </radialGradient>
            <radialGradient id="heatShelfGrad" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#f59e0b" stopOpacity={isShelfOOS ? "0.7" : "0.3"} />
              <stop offset="60%" stopColor="#10b981" stopOpacity="0.15" />
              <stop offset="100%" stopColor="#10b981" stopOpacity="0" />
            </radialGradient>
            <radialGradient id="heatAisleGrad" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#818cf8" stopOpacity={occupancy > 15 ? "0.55" : "0.25"} />
              <stop offset="70%" stopColor="#38bdf8" stopOpacity="0.1" />
              <stop offset="100%" stopColor="#38bdf8" stopOpacity="0" />
            </radialGradient>

            {/* Glowing Gradients */}
            <linearGradient id="queueZoneGrad" x1="0" y1="0" x2="0" y2="1">
              <stop
                offset="0%"
                stopColor={queueAlertActive ? "#f43f5e" : "#22d3ee"}
                stopOpacity={queueAlertActive ? "0.25" : "0.12"}
              />
              <stop
                offset="100%"
                stopColor={queueAlertActive ? "#f43f5e" : "#22d3ee"}
                stopOpacity="0.02"
              />
            </linearGradient>

            <linearGradient id="shelfGrad" x1="0" y1="0" x2="1" y2="0">
              <stop
                offset="0%"
                stopColor={isShelfOOS ? "#f43f5e" : isShelfLow ? "#f59e0b" : "#10b981"}
                stopOpacity="0.28"
              />
              <stop
                offset="100%"
                stopColor={isShelfOOS ? "#f43f5e" : isShelfLow ? "#f59e0b" : "#10b981"}
                stopOpacity="0.06"
              />
            </linearGradient>
          </defs>

          {/* Background Grid */}
          <rect width="1000" height="562" fill="url(#twinGrid)" />

          {/* Optional Heatmap Overlay */}
          {showHeatmap && (
            <g className="heatmap-layer pointer-events-none transition-all duration-500">
              {/* Queue zone heat bubble */}
              <circle cx="340" cy="380" r="160" fill="url(#heatQueueGrad)" />
              {/* Shelf zone heat bubble */}
              <circle cx="770" cy="270" r="150" fill="url(#heatShelfGrad)" />
              {/* Central promenade heat bubble */}
              <circle cx="500" cy="180" r="140" fill="url(#heatAisleGrad)" />
            </g>
          )}

          {/* Store Perimeter Walls */}
          <rect
            x="20"
            y="20"
            width="960"
            height="522"
            rx="16"
            fill="none"
            stroke="rgba(255,255,255,0.12)"
            strokeWidth="2"
            strokeDasharray="6 4"
          />

          {/* ── Entrance & Exit Doors ───────────────────── */}
          <g transform="translate(40, 520)">
            <rect x="0" y="0" width="120" height="18" rx="4" fill="#0e1322" stroke="#38bdf8" strokeWidth="1.5" />
            <text x="60" y="12" fill="#38bdf8" fontSize="10" fontWeight="bold" fontFamily="monospace" textAnchor="middle">
              MAIN ENTRANCE
            </text>
          </g>

          <g transform="translate(840, 520)">
            <rect x="0" y="0" width="120" height="18" rx="4" fill="#0e1322" stroke="#64748b" strokeWidth="1.5" />
            <text x="60" y="12" fill="#94a3b8" fontSize="10" fontWeight="bold" fontFamily="monospace" textAnchor="middle">
              STORE EXIT
            </text>
          </g>

          {/* ── Checkout Counter Zone (Left) ────────────── */}
          {/* Matches config.json: [0.15, 0.30] -> [0.55, 0.85] -> x: 150-550, y: 168-477 */}
          <g
            className="cursor-pointer transition-all"
            onMouseEnter={() => setHoveredZone("queue")}
            onMouseLeave={() => setHoveredZone(null)}
          >
            <rect
              x="150"
              y="168"
              width="400"
              height="309"
              rx="12"
              fill="url(#queueZoneGrad)"
              stroke={queueAlertActive ? "#f43f5e" : "#22d3ee"}
              strokeWidth={queueAlertActive ? "2.5" : "1.5"}
              strokeDasharray={queueAlertActive ? "0" : "5 5"}
            />
            <text
              x="165"
              y="192"
              fill={queueAlertActive ? "#f43f5e" : "#22d3ee"}
              fontSize="11"
              fontWeight="900"
              fontFamily="monospace"
              letterSpacing="0.1em"
            >
              ZONE: CHECKOUT COUNTER 1 {queueAlertActive && "🚨 BOTTLENECK SURGE"}
            </text>

            {/* Physical Cashier Desks */}
            <rect x="180" y="215" width="130" height="28" rx="6" fill="#141b2e" stroke="#22d3ee" strokeWidth="1.2" />
            <text x="245" y="233" fill="#ffffff" fontSize="10" fontWeight="bold" fontFamily="monospace" textAnchor="middle">
              CASHIER 01 [ACTIVE]
            </text>

            <rect x="370" y="215" width="130" height="28" rx="6" fill="#141b2e" stroke={queueAlertActive ? "#f43f5e" : "#475569"} strokeWidth="1.2" />
            <text x="435" y="233" fill={queueAlertActive ? "#fca5a5" : "#94a3b8"} fontSize="10" fontWeight="bold" fontFamily="monospace" textAnchor="middle">
              {queueAlertActive ? "CASHIER 02 [DISPATCHING]" : "CASHIER 02 [STANDBY]"}
            </text>

            {/* Shopper Centroid Dots in Queue */}
            {Array.from({ length: Math.min(18, queueCount) }).map((_, i) => {
              const row = i % 3;
              const col = Math.floor(i / 3);
              const dotX = 220 + row * 32;
              const dotY = 275 + col * 34;
              return (
                <g key={i} className="animate-pulse">
                  <circle
                    cx={dotX}
                    cy={dotY}
                    r="8"
                    fill={queueAlertActive ? "#f43f5e" : "#22d3ee"}
                    stroke="#080a11"
                    strokeWidth="2"
                  />
                  <circle
                    cx={dotX}
                    cy={dotY}
                    r="12"
                    fill="none"
                    stroke={queueAlertActive ? "rgba(244,63,94,0.4)" : "rgba(34,211,238,0.4)"}
                    strokeWidth="1"
                  />
                  <text
                    x={dotX}
                    y={dotY + 3}
                    fill="#080a11"
                    fontSize="8"
                    fontWeight="bold"
                    textAnchor="middle"
                    fontFamily="monospace"
                  >
                    {i + 1}
                  </text>
                </g>
              );
            })}

            {queueCount === 0 && (
              <text x="350" y="320" fill="#475569" fontSize="12" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
                Queue Empty (Flow Optimal)
              </text>
            )}
          </g>

          {/* ── Shelf Inventory Zone (Right) ─────────────── */}
          {/* Matches config.json: [0.65, 0.20] -> [0.90, 0.65] -> x: 650-900, y: 112-365 */}
          <g
            className="cursor-pointer transition-all"
            onMouseEnter={() => setHoveredZone("shelf")}
            onMouseLeave={() => setHoveredZone(null)}
          >
            <rect
              x="650"
              y="112"
              width="250"
              height="253"
              rx="12"
              fill="url(#shelfGrad)"
              stroke={isShelfOOS ? "#f43f5e" : isShelfLow ? "#f59e0b" : "#10b981"}
              strokeWidth={isShelfOOS ? "2.5" : "1.5"}
            />
            <text
              x="665"
              y="136"
              fill={isShelfOOS ? "#f43f5e" : isShelfLow ? "#f59e0b" : "#10b981"}
              fontSize="11"
              fontWeight="900"
              fontFamily="monospace"
              letterSpacing="0.1em"
            >
              AISLE 1: SNACKS & BEVERAGES
            </text>

            {/* Product Rack Trays */}
            {[0, 1, 2].map((idx) => {
              const trayY = 160 + idx * 62;
              return (
                <g key={idx}>
                  <rect
                    x="670"
                    y={trayY}
                    width="210"
                    height="46"
                    rx="6"
                    fill="#0e1322"
                    stroke="rgba(255,255,255,0.08)"
                    strokeWidth="1"
                  />
                  {/* Item Blocks */}
                  {[0, 1, 2, 3, 4].map((itemIdx) => {
                    const itemX = 680 + itemIdx * 40;
                    const isVisible = isShelfOOS ? false : isShelfLow ? itemIdx < 2 : true;
                    return (
                      <rect
                        key={itemIdx}
                        x={itemX}
                        y={trayY + 8}
                        width="30"
                        height="30"
                        rx="4"
                        fill={
                          isVisible
                            ? isShelfLow
                              ? "#f59e0b"
                              : "#10b981"
                            : "rgba(255,255,255,0.03)"
                        }
                        stroke={isVisible ? "rgba(0,0,0,0.3)" : "rgba(255,255,255,0.04)"}
                        strokeWidth="1"
                      />
                    );
                  })}
                </g>
              );
            })}

            {isShelfOOS && (
              <g transform="translate(775, 342)">
                <rect x="-85" y="-12" width="170" height="22" rx="4" fill="#881337" stroke="#f43f5e" strokeWidth="1" />
                <text x="0" y="2" fill="#fda4af" fontSize="9" fontWeight="black" fontFamily="monospace" textAnchor="middle">
                  ⚠ OUT OF STOCK (0 SKUs)
                </text>
              </g>
            )}
          </g>

          {/* ── Center Browsing Footfall Hub ─────────────── */}
          <g transform="translate(380, 40)">
            <rect x="0" y="0" width="240" height="70" rx="10" fill="#0e1322" stroke="rgba(255,255,255,0.07)" strokeWidth="1" />
            <text x="120" y="24" fill="#94a3b8" fontSize="10" fontWeight="bold" fontFamily="monospace" textAnchor="middle">
              MAIN AISLE PROMENADE
            </text>
            <text x="120" y="48" fill="#38bdf8" fontSize="18" fontWeight="black" fontFamily="monospace" textAnchor="middle">
              {occupancy} SHOPPERS
            </text>
          </g>
        </svg>

        {/* Live Hover Info Pill */}
        {hoveredZone && (
          <div className="absolute bottom-3 left-3 rounded-lg border border-white/10 bg-slate-900/95 px-3 py-1.5 text-xs font-mono text-white shadow-xl backdrop-blur-md">
            {hoveredZone === "queue" && (
              <span>
                Queue Zone: <strong>{queueCount} Customers</strong> | Alert Threshold: 120s
              </span>
            )}
            {hoveredZone === "shelf" && (
              <span>
                Aisle 1 Rack: <strong>{aisle1?.item_count ?? 0} SKUs</strong> | Status:{" "}
                <strong className={isShelfOOS ? "text-rose-400" : "text-emerald-400"}>
                  {aisle1?.status ?? "NORMAL"}
                </strong>
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
