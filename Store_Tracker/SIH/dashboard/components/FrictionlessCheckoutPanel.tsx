"use client";

import React, { useState, useEffect } from "react";
import { RetailTelemetry, VirtualBasket, PickEvent } from "../types/retail";

interface FrictionlessCheckoutProps {
  telemetry: RetailTelemetry | null;
}

export default function FrictionlessCheckoutPanel({ telemetry }: FrictionlessCheckoutProps) {
  const [mounted, setMounted] = useState(false);
  const [selectedShopperId, setSelectedShopperId] = useState<number | null>(null);
  const [checkedOutShoppers, setCheckedOutShoppers] = useState<Record<number, boolean>>({});
  const [showQrModal, setShowQrModal] = useState<boolean>(false);
  const [lastCheckoutReceipt, setLastCheckoutReceipt] = useState<{
    shopperId: number;
    total: number;
    itemsCount: number;
    time: string;
    txnId: string;
  } | null>(null);

  useEffect(() => {
    setMounted(true);
  }, []);

  // Fallback realistic baskets if sim just started
  const defaultBaskets: VirtualBasket[] = [
    {
      shopper_id: 1,
      state: "IN_QUEUE",
      item_count: 2,
      total_inr: 80,
      last_pick_time: "Just now",
      items: [
        { id: "sku_coke", name: "Coca-Cola Can (330ml)", brand: "Coca-Cola", price: "Rs 40", price_num: 40, icon: "🥤" },
        { id: "sku_kitkat", name: "KitKat 4-Finger (38g)", brand: "KitKat", price: "Rs 40", price_num: 40, icon: "🍫" }
      ]
    },
    {
      shopper_id: 3,
      state: "BROWSING",
      item_count: 3,
      total_inr: 125,
      last_pick_time: "12s ago",
      items: [
        { id: "sku_lays", name: "Lay's Classic Salted", brand: "Lay's", price: "Rs 20", price_num: 20, icon: "🍟" },
        { id: "sku_amul", name: "Amul Pasteurised Butter (100g)", brand: "Amul", price: "Rs 55", price_num: 55, icon: "🧈" },
        { id: "sku_maggi", name: "Maggi 2-Minute Noodles", brand: "Nestle", price: "Rs 50", price_num: 50, icon: "🍜" }
      ]
    }
  ];

  const liveBaskets = (telemetry?.virtual_baskets && telemetry.virtual_baskets.length > 0)
    ? telemetry.virtual_baskets
    : defaultBaskets;

  const defaultPicks: PickEvent[] = [
    { shopper_id: 1, brand: "Coca-Cola", name: "Coca-Cola Can (330ml)", price: "Rs 40", price_num: 40, icon: "🥤", time: "11:04:12" },
    { shopper_id: 1, brand: "KitKat", name: "KitKat 4-Finger (38g)", price: "Rs 40", price_num: 40, icon: "🍫", time: "11:04:15" },
    { shopper_id: 3, brand: "Amul", name: "Amul Pasteurised Butter", price: "Rs 55", price_num: 55, icon: "🧈", time: "11:04:28" },
    { shopper_id: 3, brand: "Nestle", name: "Maggi 2-Minute Noodles", price: "Rs 50", price_num: 50, icon: "🍜", time: "11:04:32" }
  ];

  const livePicks = (telemetry?.recent_picks && telemetry.recent_picks.length > 0)
    ? telemetry.recent_picks
    : defaultPicks;

  const activeShopper = liveBaskets.find(b => b.shopper_id === (selectedShopperId ?? liveBaskets[0]?.shopper_id)) || liveBaskets[0];

  const handle1TapCheckout = (shopper: VirtualBasket) => {
    const txn = "UPI" + Math.floor(100000000 + Math.random() * 900000000);
    setCheckedOutShoppers(prev => ({ ...prev, [shopper.shopper_id]: true }));
    setLastCheckoutReceipt({
      shopperId: shopper.shopper_id,
      total: shopper.total_inr,
      itemsCount: shopper.item_count,
      time: mounted ? new Date().toLocaleTimeString() : "11:05:00",
      txnId: txn
    });
    setShowQrModal(true);
  };

  return (
    <div className="glass-card relative overflow-hidden rounded-2xl p-6 space-y-6 border border-white/[0.08] bg-slate-900/60 shadow-xl">
      <div className="absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-transparent via-emerald-400/60 to-transparent" />

      {/* Header Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-5 border-b border-white/[0.08]">
        <div className="flex items-start gap-3">
          <div className="p-3 bg-gradient-to-br from-emerald-500 to-teal-600 rounded-xl text-white shadow-lg shadow-emerald-500/25 flex items-center justify-center text-xl font-bold">
            ⚡
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base sm:text-lg font-black text-white tracking-tight">
                Autonomous Pick-to-Basket Vision Checkout
              </h2>
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                ✨ Amazon Go-style Scan-Free
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Zero barcode scanning. AI tracks hand reach, item extraction, and live shopper basket accumulation.
            </p>
          </div>
        </div>

        {/* Top KPI Quick Strip */}
        <div className="flex items-center gap-3 bg-slate-950/80 p-2.5 rounded-xl border border-white/[0.08]">
          <div className="px-3 py-1 text-center">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Checkout Time</span>
            <span className="text-lg font-black font-mono text-emerald-400">3.2s</span>
            <span className="text-[10px] text-slate-500 block line-through">48s POS</span>
          </div>
          <div className="w-px h-8 bg-white/10" />
          <div className="px-3 py-1 text-center">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Vision Accuracy</span>
            <span className="text-lg font-black font-mono text-cyan-400">99.8%</span>
            <span className="text-[10px] text-emerald-400 block font-semibold">-93% Wait</span>
          </div>
        </div>
      </div>

      {/* Main Grid: Left Baskets & Selection, Right UPI Checkout Terminal & Live Pick Log */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* LEFT COLUMN: Active Virtual Baskets (7 Cols) */}
        <div className="lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-black uppercase tracking-wider text-slate-300 flex items-center gap-2">
              <span>🛒</span>
              Active Shopper Virtual Baskets ({liveBaskets.length})
            </h3>
            <span className="text-[11px] text-slate-400">Click customer to inspect & bill</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {liveBaskets.map((basket) => {
              const isSelected = (activeShopper?.shopper_id === basket.shopper_id);
              const isDone = checkedOutShoppers[basket.shopper_id];

              return (
                <div
                  key={basket.shopper_id}
                  onClick={() => setSelectedShopperId(basket.shopper_id)}
                  className={`cursor-pointer rounded-xl border p-4 transition-all duration-200 relative overflow-hidden ${
                    isSelected 
                      ? "border-emerald-500/80 bg-emerald-950/25 shadow-[0_0_15px_rgba(16,185,129,0.15)] ring-1 ring-emerald-500/40" 
                      : "border-white/[0.07] bg-slate-900/40 hover:border-white/20 hover:bg-slate-900/60"
                  }`}
                >
                  {isDone && (
                    <div className="absolute top-2 right-2 bg-emerald-500 text-slate-950 text-[9px] font-black px-2 py-0.5 rounded-full flex items-center gap-1 shadow-sm">
                      ✓ BILLED
                    </div>
                  )}

                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 rounded-lg bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 flex items-center justify-center font-black text-xs font-mono">
                        #{basket.shopper_id}
                      </div>
                      <div>
                        <div className="text-xs font-bold text-white">Customer #{basket.shopper_id}</div>
                        <div className="text-[10px] text-slate-400 font-mono capitalize">
                          {basket.state === "IN_QUEUE" ? "Standing at POS" : "Browsing Aisles"}
                        </div>
                      </div>
                    </div>
                    {!isDone && (
                      <div className="text-right">
                        <div className="text-base font-black font-mono text-emerald-400">₹{basket.total_inr}</div>
                        <div className="text-[10px] text-slate-400">{basket.item_count} items</div>
                      </div>
                    )}
                  </div>

                  {/* Item Pills */}
                  <div className="space-y-1.5 mt-3 pt-3 border-t border-white/[0.06]">
                    {basket.items.map((item, idx) => (
                      <div key={idx} className="flex items-center justify-between text-xs py-0.5">
                        <span className="text-slate-300 truncate flex items-center gap-1.5 max-w-[170px]">
                          <span>{item.icon}</span>
                          <span className="truncate">{item.name}</span>
                        </span>
                        <span className="font-mono font-bold text-slate-200">{item.price}</span>
                      </div>
                    ))}
                  </div>

                  <div className="mt-3 pt-2 border-t border-white/[0.06] flex items-center justify-between text-[10px] text-slate-500 font-mono">
                    <span>Pick: {basket.last_pick_time}</span>
                    <span className="text-emerald-400 font-bold flex items-center gap-1">
                      Tap to bill →
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Real-time Hand Pick Feed */}
          <div className="mt-4 pt-4 border-t border-white/[0.06]">
            <h4 className="text-[11px] font-black uppercase tracking-wider text-slate-400 mb-2 flex items-center gap-1.5">
              <span>⏱️</span>
              Vision Sensor Stream: Real-Time Hand-Pick Detections
            </h4>
            <div className="bg-slate-950/70 rounded-xl border border-white/[0.06] divide-y divide-white/[0.04] max-h-40 overflow-y-auto">
              {livePicks.map((pick, i) => (
                <div key={i} className="p-2 px-3 flex items-center justify-between text-xs hover:bg-white/[0.02] transition-colors">
                  <div className="flex items-center gap-2">
                    <span className="text-sm">{pick.icon}</span>
                    <div>
                      <span className="font-bold text-cyan-300">Customer #{pick.shopper_id}</span>
                      <span className="text-slate-400"> reached shelf and picked </span>
                      <span className="font-semibold text-slate-200">{pick.name}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2.5">
                    <span className="font-mono font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20 text-[11px]">
                      {pick.price}
                    </span>
                    <span className="text-slate-500 text-[10px] font-mono">{pick.time}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* RIGHT COLUMN: Autonomous 1-Tap UPI Terminal & Scan & Go QR (5 Cols) */}
        <div className="lg:col-span-5 bg-slate-950/90 rounded-xl p-5 text-white flex flex-col justify-between shadow-lg border border-white/[0.08]">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-white/[0.08]">
              <div className="flex items-center gap-2">
                <span className="text-base">🧾</span>
                <h3 className="font-bold text-xs tracking-wider uppercase text-slate-200">Instant Smart POS</h3>
              </div>
              <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                ● Live Sync
              </span>
            </div>

            {activeShopper ? (
              <div className="mt-4 space-y-4">
                <div className="bg-slate-900/80 rounded-xl p-3.5 border border-white/[0.06]">
                  <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
                    <span>Shopper ID: <strong className="text-cyan-300">#{activeShopper.shopper_id}</strong></span>
                    <span className="text-emerald-400 font-semibold">✓ Vision Confirmed</span>
                  </div>

                  <div className="space-y-1.5 max-h-32 overflow-y-auto pr-1">
                    {activeShopper.items.map((item, idx) => (
                      <div key={idx} className="flex items-center justify-between text-xs">
                        <span className="text-slate-300 flex items-center gap-1.5 truncate">
                          <span>{item.icon}</span>
                          <span className="truncate">{item.name}</span>
                        </span>
                        <span className="font-mono font-bold text-white ml-2">{item.price}</span>
                      </div>
                    ))}
                  </div>

                  <div className="mt-3 pt-3 border-t border-white/[0.08] flex items-center justify-between">
                    <div>
                      <span className="text-[10px] text-slate-400 block uppercase tracking-wider">Total Due (GST Included)</span>
                      <span className="text-2xl font-black font-mono text-emerald-400">₹{activeShopper.total_inr}.00</span>
                    </div>
                    <span className="text-xs text-slate-400">{activeShopper.item_count} items</span>
                  </div>
                </div>

                {/* Instant Action: 1-Tap UPI QR or Autonomous Exit */}
                <div className="space-y-2">
                  <button
                    onClick={() => handle1TapCheckout(activeShopper)}
                    className="w-full py-3 px-4 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-slate-950 font-black rounded-xl transition-all shadow-lg shadow-emerald-500/20 flex items-center justify-center gap-2 text-xs uppercase tracking-wider cursor-pointer"
                  >
                    <span>📱</span>
                    Simulate 1-Tap UPI Scan & Go (₹{activeShopper.total_inr})
                  </button>
                  <p className="text-[10px] text-center text-slate-500">
                    Bypasses cashier entirely. Payment pushes directly to customer WhatsApp/SMS.
                  </p>
                </div>
              </div>
            ) : (
              <div className="text-center py-12 text-slate-500 text-xs">
                No active shopper selected.
              </div>
            )}
          </div>

          {/* Autonomous Kirana Highlights */}
          <div className="mt-5 pt-3 border-t border-white/[0.06] text-[11px] space-y-1.5 text-slate-400">
            <div className="flex items-center justify-between">
              <span className="text-slate-300">🛡️ Shrinkage Prevention:</span>
              <span className="text-emerald-400 font-mono font-bold">99.8% exit match</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-300">📈 Store Throughput:</span>
              <span className="text-cyan-400 font-mono font-bold">4.8x faster peak turnover</span>
            </div>
          </div>
        </div>

      </div>

      {/* QR Code / Receipt Modal */}
      {showQrModal && lastCheckoutReceipt && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-emerald-500/40 rounded-2xl max-w-sm w-full p-6 shadow-2xl text-center space-y-4 animate-in fade-in zoom-in duration-200">
            <div className="w-12 h-12 bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 rounded-full flex items-center justify-center mx-auto text-2xl">
              ✓
            </div>

            <div>
              <h3 className="text-base font-black text-white">Autonomous Payment Verified!</h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Scan-free checkout completed in 3.1s via UPI Intent
              </p>
            </div>

            {/* Generated UPI QR Visual */}
            <div className="p-3 bg-white rounded-xl inline-block mx-auto">
              <div className="w-32 h-32 bg-white p-1 border border-slate-300 rounded flex flex-col items-center justify-center relative">
                <div className="grid grid-cols-4 gap-1 w-24 h-24 p-1">
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-white border-2 border-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-white border-2 border-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-white border-2 border-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                  <div className="bg-white border-2 border-slate-900 rounded-sm"></div>
                  <div className="bg-slate-900 rounded-sm"></div>
                </div>
                <span className="absolute bottom-1 text-[8px] font-black text-slate-900 tracking-wider">
                  UPI AUTOPAY
                </span>
              </div>
            </div>

            <div className="bg-slate-950/80 rounded-xl p-3 text-xs text-slate-300 text-left space-y-1 font-mono border border-white/[0.06]">
              <div className="flex justify-between">
                <span className="text-slate-400">Shopper:</span>
                <span className="font-bold text-white">Customer #{lastCheckoutReceipt.shopperId}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Amount:</span>
                <span className="font-bold text-emerald-400">₹{lastCheckoutReceipt.total}.00</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Txn Ref:</span>
                <span className="text-slate-300">{lastCheckoutReceipt.txnId}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Timestamp:</span>
                <span className="text-slate-300">{lastCheckoutReceipt.time}</span>
              </div>
            </div>

            <button
              onClick={() => setShowQrModal(false)}
              className="w-full py-2.5 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-slate-950 text-xs font-black uppercase tracking-wider rounded-xl transition-all cursor-pointer shadow-md"
            >
              Close & Continue Monitoring
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
