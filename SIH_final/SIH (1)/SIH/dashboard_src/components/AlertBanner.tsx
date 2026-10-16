"use client";
// SIH 2026 — Full-width Flashing Alert Banner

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

  const messages: string[] = [];
  if (queueAlert)
    messages.push("🚨 CHECKOUT BOTTLENECK — Queue wait time exceeded threshold!");
  if (oosAlert)
    messages.push(
      `📦 SHELF OUT-OF-STOCK — ${oosShelfName ?? "Shelf"} requires immediate restocking!`
    );

  return (
    <div className="w-full rounded-xl border border-rose-500/50 bg-rose-500/10 px-6 py-4 animate-pulse">
      <div className="flex items-start gap-3">
        <span className="text-rose-400 text-xl">⚠</span>
        <div>
          <p className="text-xs font-black uppercase tracking-widest text-rose-400 mb-1">
            Active Store Alert{messages.length > 1 ? "s" : ""}{" "}
            {storeStatus && `— Store Status: ${storeStatus}`}
          </p>
          {messages.map((msg, i) => (
            <p key={i} className="text-sm font-semibold text-rose-300">
              {msg}
            </p>
          ))}
        </div>
      </div>
    </div>
  );
}
