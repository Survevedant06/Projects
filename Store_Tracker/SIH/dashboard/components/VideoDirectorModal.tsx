"use client";
// SIH 2026 — Edge Retail Intelligence Platform
// Broadcast Video Pitch Director — Non-blocking Floating Teleprompter Dock
// Plays real audible voiceover narration while the entire dashboard runs live in the background

import { useState, useEffect, useRef } from "react";
import { getApiBaseUrl } from "../lib/config";

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onSelectTab: (tab: "floor" | "analytics" | "system" | "executive") => void;
  onOptimisticUpdate?: (patch: any) => void;
  apiBaseUrl?: string;
}

interface Scene {
  id: number;
  startSec: number;
  endSec: number;
  title: string;
  tab: "floor" | "analytics" | "system" | "executive";
  actionLabel: string;
  endpoint: string;
  method: "POST" | "GET";
  patch?: any;
  scriptEn: string;
  scriptHi: string;
}

const SCENES: Scene[] = [
  {
    id: 1,
    startSec: 0,
    endSec: 12,
    title: "Scene 1: Zero-Cloud Edge Compute Baseline",
    tab: "floor",
    actionLabel: "Baseline store operation active...",
    endpoint: "/api/simulation/reset",
    method: "POST",
    patch: {
      total_store_occupancy: 6,
      queue_count: 1,
      max_wait_time_sec: 15.0,
      store_status: "NORMAL",
      queue_alert_active: false,
    },
    scriptEn:
      "Esteemed judges, welcome to the Edge Retail Intelligence Platform. Unlike traditional systems that upload gigabytes of CCTV video to expensive cloud servers, our platform runs 100% on-device in local RAM with zero monthly cloud bills.",
    scriptHi:
      "नमस्ते जजेज। हमारे एज रिटेल इंटेलिजेंस प्लेटफॉर्म में आपका स्वागत है। हमारा पूरा सिस्टम बिना किसी क्लाउड खर्च के पूरी तरह लोकल डिवाइस पर चलता है।",
  },
  {
    id: 2,
    startSec: 12,
    endSec: 25,
    title: "Scene 2: Shopper Influx & ByteTrack Kalman Filter",
    tab: "floor",
    actionLabel: "Simulating +15 shopper influx...",
    endpoint: "/api/simulation/crowd/surge?delta=15",
    method: "POST",
    patch: {
      total_store_occupancy: 22,
      store_status: "BUSY",
    },
    scriptEn:
      "Look at the live 2D digital twin and camera HUD: as shoppers enter, our YOLOv8 model with ByteTrack maintains persistent identity tracking even during heavy occlusion, updating store occupancy at sub-30ms edge latency.",
    scriptHi:
      "लाइव डिजिटल ट्विन और कैमरा स्क्रीन पर देखें: कस्टमर आते ही हमारा मॉडल बिना किसी रुकावट के लगातार ट्रैकिंग करता है।",
  },
  {
    id: 3,
    startSec: 25,
    endSec: 40,
    title: "Scene 3: Queue Bottleneck & Voice Alert",
    tab: "floor",
    actionLabel: "Triggering queue congestion + Store Voice PA...",
    endpoint: "/api/simulation/queue/surge?delta=6",
    method: "POST",
    patch: {
      queue_count: 7,
      max_wait_time_sec: 125.0,
      store_status: "CRITICAL",
      queue_alert_active: true,
    },
    scriptEn:
      "When Counter 1 queue dwell exceeds the 60-second SLA, the system immediately predicts queue growth, triggers an in-store voice announcement, and generates a transparent AI recommendation with 98% confidence.",
    scriptHi:
      "जब काउंटर 1 पर कतार बढ़ती है, सिस्टम तुरंत इन-स्टोर वॉइस अलर्ट बजाता है और काउंटर 2 शुरू करने की सिफारिश करता है।",
  },
  {
    id: 4,
    startSec: 40,
    endSec: 50,
    title: "Scene 4: Closed-Loop AI Action (Cashier 2 Opens)",
    tab: "floor",
    actionLabel: "Opening Cashier 2 to relieve queue...",
    endpoint: "/api/simulation/counter/open3",
    method: "POST",
    patch: {
      queue_count: 2,
      max_wait_time_sec: 22.0,
      store_status: "NORMAL",
      queue_alert_active: false,
    },
    scriptEn:
      "Opening Cashier 2 relieves congestion immediately: customer wait time drops to 22 seconds, preventing lost cart revenue as shown on our live ROI dashboard.",
    scriptHi:
      "काउंटर 2 खुलते ही वेटिंग टाइम 22 सेकंड तक गिर जाता है, जिससे दुकान का रेवेन्यू नुकसान बचता है।",
  },
  {
    id: 5,
    startSec: 50,
    endSec: 60,
    title: "Scene 5: DPDP Act 2023 Air-Gap Verification",
    tab: "system",
    actionLabel: "Executing DPDP Act 2023 air-gap audit...",
    endpoint: "/api/audit/privacy",
    method: "GET",
    scriptEn:
      "Finally, under India's DPDP Act 2023, zero customer video leaves the premises. We provide cryptographically verified air-gap proof: zero WAN calls and zero disk writes. This is production-ready retail AI for Bharat.",
    scriptHi:
      "अंत में, भारत के DPDP एक्ट 2023 के तहत शून्य वीडियो अपलोड होता है। 100% एयर-गैप सुरक्षा के साथ यह भारतीय रिटेल के लिए तैयार है।",
  },
];

export default function VideoDirectorModal({
  isOpen,
  onClose,
  onSelectTab,
  onOptimisticUpdate,
  apiBaseUrl: propApiUrl,
}: Props) {
  const apiBaseUrl = propApiUrl || getApiBaseUrl();
  const [isRunning, setIsRunning] = useState(false);
  const [isMinimized, setIsMinimized] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [countdown, setCountdown] = useState<number | null>(null);
  const [voiceMuted, setVoiceMuted] = useState(false);
  const [language, setLanguage] = useState<"en" | "hi">("en");
  const timerRef = useRef<NodeJS.Timeout | null>(null);
  const executedScenes = useRef<Set<number>>(new Set());

  // Determine active scene based on elapsed seconds
  const currentScene = SCENES.find(
    (s) => elapsedSec >= s.startSec && elapsedSec < s.endSec
  ) || SCENES[SCENES.length - 1];

  // Audible voiceover engine using SpeechSynthesis
  const speakVoiceover = (text: string) => {
    if (voiceMuted || typeof window === "undefined" || !window.speechSynthesis) return;

    try {
      window.speechSynthesis.cancel(); // stop any prior speech
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 1.05;
      utterance.pitch = 1.0;
      utterance.volume = 1.0;
      utterance.lang = language === "hi" ? "hi-IN" : "en-IN";

      // Match natural voice if available
      const voices = window.speechSynthesis.getVoices();
      const match = voices.find(
        (v) => (language === "hi" ? v.lang.includes("hi") : (v.lang.includes("en-IN") || v.lang.includes("en-GB") || v.lang.includes("en-US")))
      );
      if (match) utterance.voice = match;

      window.speechSynthesis.speak(utterance);
    } catch (e) {
      console.warn("Voiceover speech error:", e);
    }
  };

  const testVoice = () => {
    speakVoiceover(
      language === "hi"
        ? "नमस्ते, यह स्मार्ट इंडिया हैकाथॉन वीडियो पिच का ऑडियो टेस्ट है।"
        : "Hello, this is an audio test for the Smart India Hackathon video pitch."
    );
  };

  const triggerSceneAction = async (scene: Scene) => {
    onSelectTab(scene.tab);
    if (scene.patch && onOptimisticUpdate) {
      onOptimisticUpdate(scene.patch);
    }

    // Speak the script audibly out loud
    const textToSpeak = language === "hi" ? scene.scriptHi : scene.scriptEn;
    speakVoiceover(textToSpeak);

    try {
      const url = `${apiBaseUrl}${scene.endpoint}`;
      await fetch(url, { method: scene.method });
    } catch {
      // Offline fallback
    }
  };

  const startDirector = () => {
    // 3-second countdown so user can hit OBS / Win+Alt+R screen record
    setCountdown(3);
  };

  useEffect(() => {
    if (countdown === null) return;
    if (countdown > 0) {
      const t = setTimeout(() => setCountdown(countdown - 1), 1000);
      return () => clearTimeout(t);
    } else {
      setCountdown(null);
      setIsRunning(true);
      setElapsedSec(0);
      executedScenes.current.clear();
      triggerSceneAction(SCENES[0]);
      executedScenes.current.add(1);
    }
  }, [countdown]);

  useEffect(() => {
    if (!isRunning) return;

    timerRef.current = setInterval(() => {
      setElapsedSec((prev) => {
        const next = prev + 1;
        if (next >= 60) {
          setIsRunning(false);
          speakVoiceover(
            language === "hi"
              ? "धन्यवाद। हमारा प्लेटफॉर्म स्मार्ट इंडिया हैकाथॉन के लिए पूरी तरह तैयार है।"
              : "Thank you. The Edge Retail Intelligence Platform is ready for Smart India Hackathon 2026."
          );
          return 60;
        }

        // Check if a new scene starts at this second
        const sceneToRun = SCENES.find((s) => s.startSec === next);
        if (sceneToRun && !executedScenes.current.has(sceneToRun.id)) {
          executedScenes.current.add(sceneToRun.id);
          triggerSceneAction(sceneToRun);
        }

        return next;
      });
    }, 1000);

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [isRunning, language, voiceMuted]);

  const resetDirector = () => {
    if (typeof window !== "undefined" && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    setIsRunning(false);
    setElapsedSec(0);
    executedScenes.current.clear();
    triggerSceneAction(SCENES[0]);
  };

  const handleClose = () => {
    if (typeof window !== "undefined" && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    setIsRunning(false);
    onClose();
  };

  if (!isOpen) return null;

  const progressPct = (elapsedSec / 60) * 100;
  const currentScript = language === "hi" ? currentScene.scriptHi : currentScene.scriptEn;

  return (
    <>
      {/* Countdown Splash (Only during 3-2-1, then vanishes completely) */}
      {countdown !== null && (
        <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-black/70 backdrop-blur-sm pointer-events-auto">
          <span className="text-9xl font-black font-mono text-cyan-400 animate-ping">
            {countdown}
          </span>
          <p className="text-base font-mono font-bold text-white mt-6 bg-slate-900/90 border border-white/20 px-6 py-2 rounded-2xl shadow-2xl">
            🔴 PRESS RECORDER NOW (Win + Alt + R or OBS)
          </p>
        </div>
      )}

      {/* ── BROADCAST STUDIO DIRECTOR DOCK (FLOATING & NON-BLOCKING) ── */}
      {/* Does NOT block the demonstration — dashboard remains 100% visible and active! */}
      <div className="fixed top-14 left-1/2 -translate-x-1/2 z-40 w-[96%] max-w-4xl transition-all duration-300">
        <div className="rounded-3xl border-2 border-cyan-500/60 bg-[#070b18]/95 shadow-[0_10px_40px_rgba(0,0,0,0.85)] backdrop-blur-xl text-slate-100 overflow-hidden">
          <div className="absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-rose-500 via-amber-400 to-cyan-400" />

          {/* Compact Top Bar */}
          <div className="flex items-center justify-between px-5 py-2.5 border-b border-white/[0.08] bg-slate-900/70">
            <div className="flex items-center gap-2.5">
              <span className="flex h-3 w-3 rounded-full bg-rose-500 animate-ping" />
              <span className="text-xs font-black font-mono uppercase tracking-wider text-rose-300">
                {isRunning ? "● REC LIVE" : "VIDEO DIRECTOR"}
              </span>
              <span className="text-xs font-mono font-bold text-cyan-400 bg-cyan-950/60 border border-cyan-500/30 px-2 py-0.5 rounded-md">
                00:{elapsedSec.toString().padStart(2, "0")} / 01:00
              </span>
              <span className="text-xs text-slate-300 font-semibold hidden md:inline truncate max-w-xs">
                {currentScene.title}
              </span>
            </div>

            {/* Top Quick Actions */}
            <div className="flex items-center gap-2">
              <button
                onClick={testVoice}
                className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-white/10 text-[11px] font-bold transition"
                title="Test audio narration voice"
              >
                🔊 Test Audio
              </button>

              <button
                onClick={() => setLanguage(language === "en" ? "hi" : "en")}
                className="px-2 py-1 rounded-lg bg-slate-800 text-violet-300 border border-white/10 text-[11px] font-bold"
              >
                {language === "en" ? "🇬🇧 EN" : "🇮🇳 HI"}
              </button>

              <button
                onClick={() => setVoiceMuted(!voiceMuted)}
                className={`p-1 rounded-lg text-xs border ${
                  voiceMuted ? "bg-rose-950/50 text-rose-400 border-rose-500/30" : "bg-emerald-950/50 text-emerald-300 border-emerald-500/30"
                }`}
                title={voiceMuted ? "Voiceover muted" : "Voiceover active"}
              >
                {voiceMuted ? "🔇" : "🔊"}
              </button>

              <button
                onClick={() => setIsMinimized(!isMinimized)}
                className="p-1 rounded-lg text-slate-400 hover:text-white text-xs border border-white/10"
                title={isMinimized ? "Expand Teleprompter" : "Minimize"}
              >
                {isMinimized ? "▼" : "▲"}
              </button>

              <button
                onClick={handleClose}
                className="p-1 rounded-lg text-slate-400 hover:text-white text-xs hover:bg-rose-950/50 transition"
                title="Close Director"
              >
                ✕
              </button>
            </div>
          </div>

          {/* Expanded Teleprompter Subtitle Banner */}
          {!isMinimized && (
            <div className="p-4 space-y-2.5 bg-black/40">
              {/* Progress Bar */}
              <div className="h-1.5 w-full rounded-full bg-slate-900 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-cyan-400 via-emerald-400 to-rose-400 transition-all duration-1000 shadow-[0_0_8px_rgba(34,211,238,0.6)]"
                  style={{ width: `${progressPct}%` }}
                />
              </div>

              {/* Audible Teleprompter Script Banner */}
              <div className="rounded-2xl border border-cyan-500/30 bg-slate-950/90 p-3 shadow-inner">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-cyan-400 flex items-center gap-1.5">
                    <span className="h-2 w-2 rounded-full bg-cyan-400 animate-pulse"></span>
                    Speaking Voiceover Narration ({language.toUpperCase()}):
                  </span>
                  <span className="text-[10px] font-mono text-slate-400">
                    Showing Tab: <strong>{currentScene.tab.toUpperCase()}</strong>
                  </span>
                </div>
                <p className="text-xs sm:text-sm font-semibold text-slate-100 leading-relaxed italic">
                  "{currentScript}"
                </p>
              </div>

              {/* Bottom Playback Controls */}
              <div className="flex items-center justify-between pt-1">
                <div className="flex items-center gap-1.5 text-[11px] font-mono text-slate-400">
                  <span>⚡ Scene {currentScene.id}/5:</span>
                  <span className="text-slate-200 font-bold">{currentScene.actionLabel}</span>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={resetDirector}
                    className="px-3 py-1 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-300 border border-white/10"
                  >
                    ↺ Reset
                  </button>

                  {!isRunning ? (
                    <button
                      onClick={startDirector}
                      className="flex items-center gap-2 px-5 py-1.5 rounded-xl bg-gradient-to-r from-rose-500 via-amber-500 to-cyan-500 text-slate-950 text-xs font-black shadow-[0_0_20px_rgba(244,63,94,0.5)] active:scale-95 transition cursor-pointer"
                    >
                      <span>▶</span>
                      <span>Start Auto-Demo & Voiceover</span>
                    </button>
                  ) : (
                    <button
                      onClick={() => {
                        setIsRunning(false);
                        if (typeof window !== "undefined" && window.speechSynthesis) {
                          window.speechSynthesis.cancel();
                        }
                      }}
                      className="px-5 py-1.5 rounded-xl bg-amber-500 text-slate-950 text-xs font-black shadow-[0_0_15px_rgba(245,158,11,0.5)] cursor-pointer"
                    >
                      ⏸ Pause
                    </button>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
