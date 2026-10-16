"use client";
// SIH 2026 — Edge Retail Intelligence Platform
// Autonomous Store Floor Audio Announcement & Chime Engine
// Synthesizes bilingual staff announcements via Web Audio & Speech APIs

import { useState, useEffect, useRef } from "react";
import { RetailTelemetry } from "../types/retail";

interface Props {
  telemetry: RetailTelemetry | null;
  isDemoActive?: boolean;
}

// Generates an airport/supermarket two-tone attention chime
function playStoreChime() {
  try {
    const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();

    const now = ctx.currentTime;
    // Tone 1: 587 Hz (D5)
    const osc1 = ctx.createOscillator();
    const gain1 = ctx.createGain();
    osc1.type = "sine";
    osc1.frequency.setValueAtTime(587.33, now);
    gain1.gain.setValueAtTime(0.2, now);
    gain1.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
    osc1.connect(gain1);
    gain1.connect(ctx.destination);
    osc1.start(now);
    osc1.stop(now + 0.35);

    // Tone 2: 880 Hz (A5)
    const osc2 = ctx.createOscillator();
    const gain2 = ctx.createGain();
    osc2.type = "sine";
    osc2.frequency.setValueAtTime(880.0, now + 0.2);
    gain2.gain.setValueAtTime(0.25, now + 0.2);
    gain2.gain.exponentialRampToValueAtTime(0.001, now + 0.65);
    osc2.connect(gain2);
    gain2.connect(ctx.destination);
    osc2.start(now + 0.2);
    osc2.stop(now + 0.65);
  } catch {
    // AudioContext blocked before user interaction
  }
}

export default function AudioAlertEngine({ telemetry, isDemoActive = false }: Props) {
  const [isEnabled, setIsEnabled] = useState(true);
  const [language, setLanguage] = useState<"en" | "hi">("en");
  const [lastSpoken, setLastSpoken] = useState<string>("");
  const prevQueueAlert = useRef(false);
  const prevOOSAlert = useRef(false);
  const lastAnnounceTime = useRef(0);

  const speak = (enText: string, hiText: string) => {
    if (!isEnabled || isDemoActive || typeof window === "undefined" || !window.speechSynthesis) return;
    const now = Date.now();
    if (now - lastAnnounceTime.current < 8000) return; // Debounce 8 seconds
    lastAnnounceTime.current = now;

    playStoreChime();

    setTimeout(() => {
      window.speechSynthesis.cancel();
      const textToSpeak = language === "hi" ? hiText : enText;
      const utterance = new SpeechSynthesisUtterance(textToSpeak);
      utterance.rate = 1.0;
      utterance.pitch = 1.05;
      utterance.lang = language === "hi" ? "hi-IN" : "en-IN";
      setLastSpoken(textToSpeak);
      window.speechSynthesis.speak(utterance);
    }, 450);
  };

  useEffect(() => {
    if (!telemetry) return;
    const queueActive = telemetry.queue_alert_active ?? false;
    const oosActive = telemetry.shelves?.some((s) => s.status === "OUT_OF_STOCK") ?? false;

    // Queue Bottleneck Trigger
    if (queueActive && !prevQueueAlert.current) {
      speak(
        "Attention Cashier 2. Queue threshold exceeded at Counter 1. Please open express lane immediately.",
        "ध्यान दें काउंटर 2। काउंटर 1 पर भीड़ अधिक है। कृपया काउंटर 2 तुरंत शुरू करें।"
      );
    }

    // Shelf OOS Trigger
    if (oosActive && !prevOOSAlert.current) {
      speak(
        "Store floor notice: Aisle 1 Snacks display is out of stock. Floor staff dispatch required.",
        "दुकान सूचना: आइल 1 स्नैक्स रैक खाली हो चुका है। कृपया तुरंत पुनः स्टॉक करें।"
      );
    }

    prevQueueAlert.current = queueActive;
    prevOOSAlert.current = oosActive;
  }, [telemetry, isEnabled, language]);

  return (
    <div className="flex items-center gap-2 text-xs font-mono">
      <button
        onClick={() => {
          const next = !isEnabled;
          setIsEnabled(next);
          if (next) playStoreChime();
        }}
        className={`flex items-center gap-1.5 px-2.5 py-1 rounded-xl border font-bold transition-all cursor-pointer ${
          isEnabled
            ? "bg-violet-500/20 text-violet-300 border-violet-500/40 shadow-[0_0_12px_rgba(167,139,250,0.3)]"
            : "bg-slate-800 text-slate-500 border-white/10"
        }`}
        title="Toggle automated in-store voice announcements"
      >
        <span>{isEnabled ? "🔊" : "🔇"}</span>
        <span className="hidden sm:inline">{isEnabled ? "Voice PA Active" : "Voice PA Muted"}</span>
      </button>

      {isEnabled && (
        <button
          onClick={() => setLanguage(language === "en" ? "hi" : "en")}
          className="px-2 py-1 rounded-xl bg-slate-800 border border-white/10 hover:border-violet-500/40 text-violet-300 font-bold transition cursor-pointer"
          title="Switch announcement language"
        >
          {language === "en" ? "🇬🇧 EN" : "🇮🇳 HI"}
        </button>
      )}

      {lastSpoken && isEnabled && (
        <span className="hidden lg:inline text-[11px] text-slate-400 italic truncate max-w-xs animate-fade-in">
          📢 "{lastSpoken}"
        </span>
      )}
    </div>
  );
}
