"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: Air-Gapped Local LAN Alert Dispatcher (local_dispatcher.py)

Solves Failure Mode #4: Air-Gapped Alert Dispatching
- Notifies in-store staff (e.g., manager tablet, POS terminal, audio buzzer) on the LAN.
- Fully air-gapped: Does NOT require internet access or paid third-party cloud APIs (Twilio/Telegram).
- Threaded non-blocking dispatch: Socket timeouts will never drop video processing FPS.
- 45-second cooldown suppression to eliminate alert fatigue.
"""

import json
import time
import urllib.request
import threading
from typing import Dict, Any, Optional


class LocalAlertDispatcher:
    """
    Asynchronous LAN webhook dispatcher with rate-limiting and offline audit logging.
    """
    def __init__(
        self,
        target_url: str = "http://192.168.1.120:5000/api/staff/alert",
        enabled: bool = False,
        cooldown_sec: float = 45.0,
        timeout_sec: float = 2.0,
        log_file: str = "local_alerts.log"
    ):
        self.target_url = target_url
        self.enabled = enabled
        self.cooldown_sec = cooldown_sec
        self.timeout_sec = timeout_sec
        self.log_file = log_file

        # Last dispatch timestamps: { alert_key: epoch }
        self._last_sent: Dict[str, float] = {}
        self._lock = threading.Lock()

    def dispatch(self, alert_type: str, message: str, payload: Dict[str, Any]) -> bool:
        """
        Dispatches a high-priority alert to the in-store LAN endpoint.

        Args:
            alert_type: Identifier e.g. "QUEUE_CONGESTION" or "SHELF_OOS"
            message: Human-readable alert text for floor staff
            payload: Supporting telemetry metadata
        """
        now = time.time()

        with self._lock:
            last_time = self._last_sent.get(alert_type, 0.0)
            if now - last_time < self.cooldown_sec:
                # Suppressed by cooldown
                return False
            self._last_sent[alert_type] = now

        # Append to offline local alert log
        self._log_locally(alert_type, message, payload)

        if not self.enabled:
            print(f"[LOCAL DISPATCHER (SIMULATED)] {alert_type}: {message}")
            return True

        # Non-blocking background worker for network POST
        thread = threading.Thread(
            target=self._send_http_post,
            args=(alert_type, message, payload),
            daemon=True
        )
        thread.start()
        return True

    def _send_http_post(self, alert_type: str, message: str, payload: Dict[str, Any]):
        """Executes the local HTTP POST request."""
        body = json.dumps({
            "event": "STORE_ALERT",
            "alert_type": alert_type,
            "message": message,
            "timestamp": time.time(),
            "telemetry": payload
        }).encode("utf-8")

        req = urllib.request.Request(
            self.target_url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as response:
                print(f"[LOCAL DISPATCHER] Alert delivered to {self.target_url} (HTTP {response.status})")
        except Exception as e:
            print(f"[LOCAL DISPATCHER WARN] LAN alert delivery failed: {e} (Logged to {self.log_file})")

    def _log_locally(self, alert_type: str, message: str, payload: Dict[str, Any]):
        """Persists alerts to disk for shift-end store manager auditing."""
        entry = {
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "alert_type": alert_type,
            "message": message,
            "telemetry": payload
        }
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception as e:
            print(f"[ERROR] Could not write to alert log: {e}")
