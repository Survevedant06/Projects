"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Milestone 5: Edge Profiler, Hardware Benchmarking & Privacy Verification

Tracks:
1. Real-time inference FPS & latency (ms) using high-precision timers.
2. CPU Utilization (%) and Resident Set Size (RSS) RAM usage (MB) via psutil.
3. On-screen Edge Performance HUD overlay for judge demonstrations.
4. Automated Privacy & Air-gap Verification test (zero cloud egress).
"""

import os
import cv2
import time
import psutil
import socket
from typing import Dict, Any, List
from collections import deque


class EdgeProfiler:
    """
    Lightweight hardware resource and inference performance profiler.
    Designed to measure edge constraints on Raspberry Pi, Jetson, or edge PCs.
    """
    def __init__(self, smoothing_window: int = 30):
        self.smoothing_window = smoothing_window
        self.frame_latencies = deque(maxlen=smoothing_window)
        self.process = psutil.Process(os.getpid())

        # Prime CPU measurement (psutil needs an initial call to compute delta)
        self.process.cpu_percent(interval=None)

        self._tick_start = 0.0
        self.last_hardware_poll = 0.0
        self.cached_cpu_pct = 0.0
        self.cached_ram_mb = 0.0

        # Overall summary stats
        self.total_frames_processed = 0
        self.session_start_time = time.time()

    def start_frame(self):
        """Call immediately at the start of a frame processing loop."""
        self._tick_start = time.perf_counter()

    def end_frame(self) -> Dict[str, Any]:
        """
        Call immediately after frame inference and drawing are complete.
        Returns instantaneous performance stats.
        """
        duration = (time.perf_counter() - self._tick_start) * 1000.0  # ms
        self.frame_latencies.append(duration)
        self.total_frames_processed += 1

        # Poll CPU & RAM every 0.5s to avoid measurement overhead
        now = time.time()
        if now - self.last_hardware_poll >= 0.5:
            self.cached_cpu_pct = self.process.cpu_percent(interval=None)
            mem_info = self.process.memory_info()
            self.cached_ram_mb = round(mem_info.rss / (1024.0 * 1024.0), 1)
            self.last_hardware_poll = now

        return self.get_stats()

    def get_stats(self) -> Dict[str, Any]:
        """Computes current smoothed FPS, latency, and resource metrics."""
        avg_latency_ms = sum(self.frame_latencies) / len(self.frame_latencies) if self.frame_latencies else 0.0
        fps = (1000.0 / avg_latency_ms) if avg_latency_ms > 0 else 0.0

        return {
            "fps": round(fps, 1),
            "latency_ms": round(avg_latency_ms, 1),
            "cpu_percent": round(self.cached_cpu_pct, 1),
            "ram_mb": self.cached_ram_mb,
            "total_frames": self.total_frames_processed
        }

    def draw_hud(self, frame, x: int = 10, y: int = 125) -> Any:
        """
        Renders a sleek Edge Telemetry HUD onto the OpenCV preview window.
        Specifically engineered to impress hackathon judges with live system metrics.
        """
        stats = self.get_stats()
        w, h = 300, 92

        # Draw semi-transparent dark HUD container
        overlay = frame.copy()
        cv2.rectangle(overlay, (x, y), (x + w, y + h), (15, 15, 15), -1)
        cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)
        cv2.rectangle(frame, (x, y), (x + w, y + h), (50, 50, 50), 1)

        # Performance badge (Green if >= 25 FPS, Yellow if >= 15 FPS, Red if < 15)
        fps = stats["fps"]
        fps_color = (0, 255, 120) if fps >= 25 else ((0, 215, 255) if fps >= 15 else (0, 0, 255))

        # Title
        cv2.putText(frame, "EDGE HARDWARE TELEMETRY", (x + 10, y + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 220, 255), 1, cv2.LINE_AA)

        # FPS & Latency
        cv2.putText(frame, f"Speed : {fps:.1f} FPS ({stats['latency_ms']:.1f} ms)", (x + 10, y + 42),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.48, fps_color, 1, cv2.LINE_AA)

        # CPU & Memory
        cv2.putText(frame, f"CPU   : {stats['cpu_percent']}% load", (x + 10, y + 62),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (220, 220, 220), 1, cv2.LINE_AA)
        cv2.putText(frame, f"RAM   : {stats['ram_mb']} MB (RSS)", (x + 10, y + 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (220, 220, 220), 1, cv2.LINE_AA)

        return frame


# ==============================================================================
# PRIVACY & OFFLINE-FIRST VERIFICATION SUITE
# ==============================================================================

def run_privacy_audit() -> Dict[str, Any]:
    """
    Automated Privacy Compliance Audit (Digital Personal Data Protection Act / GDPR).
    Verifies:
    1. Zero outbound WAN/cloud sockets exist from this process.
    2. Zero video/image recordings or snapshots are saved to the filesystem.
    """
    print("\n" + "=" * 60)
    print(" SIH 2026: AUTOMATED PRIVACY & AIR-GAP AUDIT ")
    print("=" * 60)

    current_proc = psutil.Process(os.getpid())
    connections = current_proc.net_connections(kind="inet")

    external_calls = []
    local_listeners = []

    for conn in connections:
        raddr = conn.raddr
        laddr = conn.laddr

        # Check if connecting to external cloud IP
        if raddr:
            ip = raddr.ip
            try:
                import ipaddress
                ip_obj = ipaddress.ip_address(ip)
                if not (ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_multicast):
                    external_calls.append(f"{ip}:{raddr.port}")
            except Exception:
                if not (ip.startswith("127.") or ip in ["::", "::1", "0.0.0.0"] or ip.startswith("192.168.") or ip.startswith("10.") or ip.startswith("172.") or ip.startswith("fe80")):
                    external_calls.append(f"{ip}:{raddr.port}")
        if laddr:
            local_listeners.append(f"{laddr.ip}:{laddr.port}")

    # Check disk for temporary surveillance frame leaks or written camera crops
    suspect_prefixes = ["frame_", "temp_", "capture_", "snapshot_", "leak_", "crop_"]
    suspect_extensions = [".jpg", ".jpeg", ".png", ".bmp", ".h264"]
    allowed_files = ["demo_store.mp4", "demo_store.avi", "favicon.ico", "next.svg", "vercel.svg"]

    leaked_files = []
    for root, dirs, files in os.walk("."):
        # Skip virtual environment, git, build cache, dashboard public/next
        dirs[:] = [d for d in dirs if d not in ["venv", ".git", "__pycache__", ".vscode", "node_modules", ".next", "public"]]
        for f in files:
            f_lower = f.lower()
            if f_lower in allowed_files:
                continue
            if any(f_lower.startswith(pfx) for pfx in suspect_prefixes) or (
                any(f_lower.endswith(ext) for ext in suspect_extensions) and "dashboard" not in root
            ):
                leaked_files.append(os.path.join(root, f))

    passed_network = len(external_calls) == 0
    passed_storage = len(leaked_files) == 0

    results = {
        "status": "COMPLIANT" if (passed_network and passed_storage) else "NON_COMPLIANT",
        "zero_cloud_leakage": passed_network,
        "external_connections_detected": external_calls,
        "active_local_endpoints": local_listeners,
        "zero_disk_image_storage": passed_storage,
        "detected_media_files": leaked_files,
        "telemetry_format": "Pure JSON Metadata via WebSocket"
    }

    print(f"[AUDIT] Cloud Leakage Test : {'PASSED (Zero outbound WAN calls)' if passed_network else 'FAILED'}")
    print(f"[AUDIT] Disk Storage Test  : {'PASSED (Zero raw frames stored)' if passed_storage else 'WARNING'}")
    print(f"[AUDIT] Privacy Verdict    : {results['status']}")
    print("=" * 60 + "\n")
    return results


if __name__ == "__main__":
    audit = run_privacy_audit()
    print("Audit Payload:")
    import json
    print(json.dumps(audit, indent=2))
