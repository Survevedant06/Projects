"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: Crowd Prediction Engine (prediction_engine.py)

Generates explainable, real-time crowd forecasts (+5, +10, +15, +30 min)
and crowd risk detection based on:
1. Recent entry/arrival velocity (lambda) vs exit/departure velocity (mu).
2. Time-series rolling slope / momentum over sliding windows.
3. Asymptotic store capacity damping.
4. Configurable comfortable store threshold (default 80 shoppers).
5. Transparent Data Quality indicators (LIVE + HISTORICAL, DEMO, SYNTHETIC, INSUFFICIENT DATA).
"""

import time
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from collections import deque


class CrowdPredictionEngine:
    """
    Explainable Edge-Native Crowd Forecasting & Risk Detection Model.
    """
    def __init__(
        self,
        max_store_capacity: int = 150,
        max_comfortable_occupancy: int = 80,
        history_window_sec: int = 600
    ):
        self.max_capacity = max_store_capacity
        self.max_comfortable_occupancy = max_comfortable_occupancy
        self.history_window_sec = history_window_sec
        # Sliding buffer: deque of (epoch, occupancy, entries, exits)
        self.history: deque = deque(maxlen=600)
        self.simulated_surge_factor: float = 0.0
        self.is_synthetic_feed: bool = False

    def record_snapshot(self, occupancy: int, entries: int = 0, exits: int = 0, timestamp: Optional[float] = None):
        """Records a 1-second telemetry point into the sliding calculation window."""
        t = timestamp or time.time()
        self.history.append((t, occupancy, entries, exits))

    def predict(self, current_occupancy: int) -> Dict[str, Any]:
        """
        Calculates explainable 5, 10, 15, and 30-minute crowd forecasts and risk.
        """
        now = time.time()
        iso_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # 1. Calculate rate of change / momentum over available points
        valid_points = [p for p in self.history if now - p[0] <= self.history_window_sec]

        if len(valid_points) >= 5:
            dt_sec = max(1.0, valid_points[-1][0] - valid_points[0][0])
            dt_min = dt_sec / 60.0

            delta_occ = valid_points[-1][1] - valid_points[0][1]
            slope_per_min = delta_occ / dt_min

            delta_entries = max(0, valid_points[-1][2] - valid_points[0][2])
            delta_exits = max(0, valid_points[-1][3] - valid_points[0][3])
            arrival_rate_per_min = round(delta_entries / dt_min, 1) if dt_min > 0 else 0.0
            departure_rate_per_min = round(delta_exits / dt_min, 1) if dt_min > 0 else 0.0

            if len(valid_points) >= 60:
                data_quality = "LIVE + HISTORICAL DATA"
                confidence_score = 0.92
            else:
                data_quality = "LIVE DATA (Short Window)"
                confidence_score = 0.75
        else:
            slope_per_min = 0.0
            arrival_rate_per_min = 1.0
            departure_rate_per_min = 1.0
            data_quality = "INSUFFICIENT DATA (Baseline)"
            confidence_score = 0.50

        # Account for interactive demo surges
        if self.simulated_surge_factor > 0:
            slope_per_min += self.simulated_surge_factor
            arrival_rate_per_min += (self.simulated_surge_factor * 1.5)
            data_quality = "DEMO DATA (Interactive Surge)"
            confidence_score = 0.95
        elif self.is_synthetic_feed:
            data_quality = "SYNTHETIC DATA (Simulation Feed)"
            confidence_score = 0.88

        # 2. Compute forecast horizons with asymptotic capacity damping
        def forecast_at(minutes: float) -> int:
            damping = 1.0 / (1.0 + (minutes * 0.025))
            projected = current_occupancy + (slope_per_min * minutes * damping)
            bounded = max(0, min(self.max_capacity, int(round(projected))))
            return bounded

        p5 = forecast_at(5.0)
        p10 = forecast_at(10.0)
        p15 = forecast_at(15.0)
        p30 = forecast_at(30.0)

        # 3. Determine Trend Classification
        if slope_per_min >= 0.4:
            trend = "RISING"
            trend_symbol = "^"
        elif slope_per_min <= -0.4:
            trend = "FALLING"
            trend_symbol = "v"
        else:
            trend = "STABLE"
            trend_symbol = "->"

        # 4. Crowd Risk Detection
        # Based on current and predicted occupancy vs max_comfortable_occupancy
        max_pred = max(p5, p10, p15, p30)
        utilization_pct = round((current_occupancy / self.max_comfortable_occupancy) * 100.0, 1)

        if max_pred >= self.max_comfortable_occupancy * 1.1 or current_occupancy >= self.max_comfortable_occupancy:
            crowd_risk = "CRITICAL"
        elif max_pred >= self.max_comfortable_occupancy * 0.85:
            crowd_risk = "HIGH"
        elif max_pred >= self.max_comfortable_occupancy * 0.60:
            crowd_risk = "MEDIUM"
        else:
            crowd_risk = "LOW"

        # Time to capacity congestion calculation
        time_to_congestion_min = None
        congestion_warning = None
        if slope_per_min > 0 and current_occupancy < self.max_comfortable_occupancy:
            mins_left = (self.max_comfortable_occupancy - current_occupancy) / slope_per_min
            if mins_left <= 30.0:
                time_to_congestion_min = round(mins_left, 1)
                congestion_warning = f"Crowd congestion predicted in approximately {int(time_to_congestion_min)} minutes."
        elif current_occupancy >= self.max_comfortable_occupancy:
            congestion_warning = "Store currently exceeds comfortable capacity threshold!"

        # 5. Explainable Rationale
        if trend == "RISING":
            explanation = (
                f"Customer arrival rate ({arrival_rate_per_min:.1f}/min) outpaces departure rate "
                f"({departure_rate_per_min:.1f}/min). Momentum: +{slope_per_min:.1f} shoppers/min."
            )
        elif trend == "FALLING":
            explanation = (
                f"Customer departure rate ({departure_rate_per_min:.1f}/min) exceeds arrival rate "
                f"({arrival_rate_per_min:.1f}/min). Relaxing by {abs(slope_per_min):.1f} shoppers/min."
            )
        else:
            explanation = (
                f"Customer arrivals ({arrival_rate_per_min:.1f}/min) and checkout exits "
                f"({departure_rate_per_min:.1f}/min) are in equilibrium."
            )

        return {
            "timestamp": iso_now,
            "current_occupancy": current_occupancy,
            "forecast": {
                "5m": p5,
                "10m": p10,
                "15m": p15,
                "30m": p30
            },
            "prediction_horizon": [5, 10, 15, 30],
            "momentum_per_min": round(slope_per_min, 2),
            "arrival_rate_per_min": arrival_rate_per_min,
            "departure_rate_per_min": departure_rate_per_min,
            "trend": trend,
            "trend_symbol": trend_symbol,
            "data_quality": data_quality,
            "confidence_score": confidence_score,
            "crowd_risk": crowd_risk,
            "max_comfortable_occupancy": self.max_comfortable_occupancy,
            "capacity_utilization_pct": utilization_pct,
            "time_to_congestion_min": time_to_congestion_min,
            "congestion_warning": congestion_warning,
            "explanation": explanation
        }

    def trigger_surge(self, additional_slope: float = 3.5):
        """Simulates an incoming crowd influx for demonstration."""
        self.simulated_surge_factor = additional_slope

    def reset_surge(self):
        """Resets the interactive surge."""
        self.simulated_surge_factor = 0.0
