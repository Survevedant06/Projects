"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: Unified Decision Engine (decision_engine.py)

The Core Intelligence Layer of Edge Retail Intelligence.
Transforms:
    SENSE → UNDERSTAND → PREDICT → RECOMMEND → ACT

Key Components:
1. Multi-Counter Queue Forecasting (Growth rates, +5m/+10m queue predictions, bottleneck ETA).
2. Smart Billing Counter Decisions (Explains WHY with real system state).
3. Staffing Allocation Directives (Proactive deployment).
4. Camera/POS Fused Inventory Replenishment.
5. Standardized Ranked Recommendation Engine with [ACKNOWLEDGE] support.
6. Overall Store Operational Status (NORMAL, WATCH, BUSY, CRITICAL).
"""

import time
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from edge_storage import LocalTelemetryDB
from prediction_engine import CrowdPredictionEngine
from inventory_engine import InventoryEngine


class DecisionEngine:
    """
    Unified rule-based and prediction-driven decision engine.
    """
    def __init__(
        self,
        db: LocalTelemetryDB,
        prediction_engine: CrowdPredictionEngine,
        inventory_engine: InventoryEngine
    ):
        self.db = db
        self.prediction_engine = prediction_engine
        self.inventory_engine = inventory_engine
        self.acknowledged_rec_ids = set()

    def acknowledge(self, rec_id: str):
        """Marks a recommendation as acknowledged by the store manager."""
        self.acknowledged_rec_ids.add(rec_id)
        print(f"[DECISION ENGINE] Recommendation '{rec_id}' acknowledged.")

    def evaluate_queues(self, counters: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculates queue growth rates and predicts queues at +5m and +10m horizons.
        """
        forecasted_counters = []
        max_q = 0
        max_wait = 0.0
        congested_count = 0

        for c in counters:
            q = c.get("queue_count", 0)
            growth = c.get("growth_rate", 0.0)
            wait = c.get("wait_time_sec", q * 15.0)
            status = c.get("status", "OPEN")

            # Project queue length at 5 and 10 minutes
            p5_q = max(0, int(round(q + (growth * 5.0)))) if status != "CLOSED" else 0
            p10_q = max(0, int(round(q + (growth * 10.0)))) if status != "CLOSED" else 0

            # Predict time to congestion (queue >= 8)
            time_to_congestion_min = None
            if growth > 0 and q < 8 and status != "CLOSED":
                time_to_congestion_min = round((8 - q) / growth, 1)

            if q > max_q: max_q = q
            if wait > max_wait: max_wait = wait
            if q >= 5: congested_count += 1

            forecasted_counters.append({
                "counter_id": c.get("counter_id"),
                "name": c.get("name"),
                "status": status,
                "current_queue": q,
                "growth_rate_per_min": round(growth, 2),
                "growth_trend": "^" if growth > 0.2 else ("v" if growth < -0.2 else "->"),
                "wait_time_sec": round(wait, 1),
                "predicted_queue_5m": p5_q,
                "predicted_queue_10m": p10_q,
                "time_to_congestion_min": time_to_congestion_min
            })

        # Calculate Queue Risk Level
        if max_q >= 7 or max_wait >= 100.0:
            queue_risk = "CRITICAL"
        elif max_q >= 4 or any(fc["predicted_queue_10m"] >= 8 for fc in forecasted_counters):
            queue_risk = "HIGH"
        elif max_q >= 2:
            queue_risk = "MEDIUM"
        else:
            queue_risk = "LOW"

        return {
            "queue_risk": queue_risk,
            "max_queue": max_q,
            "max_wait_time_sec": max_wait,
            "congested_counter_count": congested_count,
            "counter_forecasts": forecasted_counters
        }

    def evaluate(
        self,
        occupancy: int,
        counters: List[Dict[str, Any]],
        shelf_statuses: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Executes unified decision logic across crowd, queue, shelf, and inventory.
        """
        now = time.time()
        iso_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        recommendations = []
        alerts = []

        # 1. Evaluate Crowd Predictions & Risk
        crowd_pred = self.prediction_engine.predict(occupancy)
        crowd_risk = crowd_pred["crowd_risk"]
        pred_15m = crowd_pred["forecast"]["15m"]
        pred_10m = crowd_pred["forecast"]["10m"]
        momentum = crowd_pred["momentum_per_min"]

        if crowd_risk == "CRITICAL":
            alerts.append({
                "category": "CROWD",
                "severity": "CRITICAL",
                "message": f"Store at critical capacity: {occupancy}/{crowd_pred['max_comfortable_occupancy']} shoppers."
            })
            recommendations.append({
                "id": "rec_crowd_limit",
                "type": "CROWD",
                "priority": "CRITICAL",
                "title": "REGULATE STORE ENTRY GATES",
                "reason": f"Store volume has reached {crowd_pred['capacity_utilization_pct']}% of comfortable limit.",
                "data": {"current_occupancy": occupancy, "capacity": crowd_pred["max_comfortable_occupancy"]},
                "timestamp": iso_now,
                "status": "ACTIVE"
            })
        elif crowd_risk == "HIGH" or crowd_pred.get("congestion_warning"):
            alerts.append({
                "category": "CROWD",
                "severity": "WARNING",
                "message": crowd_pred.get("congestion_warning") or f"Rapid crowd influx: +{momentum:.1f} shoppers/min."
            })

        # 2. Evaluate Multi-Counter Queue Intelligence
        queue_eval = self.evaluate_queues(counters)
        queue_risk = queue_eval["queue_risk"]
        forecasts = queue_eval["counter_forecasts"]
        open_counters = [c for c in forecasts if c["status"] in ["OPEN", "CONGESTED"]]
        closed_counters = [c for c in forecasts if c["status"] == "CLOSED"]

        # Proactive Counter Opening Directives
        max_q = queue_eval["max_queue"]
        max_wait = queue_eval["max_wait_time_sec"]

        # Severe congestion detected
        if max_q >= 6 or max_wait >= 80.0:
            alerts.append({
                "category": "QUEUE",
                "severity": "CRITICAL",
                "message": f"Severe queue congestion: {max_q} customers waiting ({max_wait:.1f}s dwell)."
            })
            if closed_counters:
                target = closed_counters[0]["name"]
                recommendations.append({
                    "id": "rec_queue_open_c3",
                    "type": "QUEUE",
                    "priority": "CRITICAL",
                    "title": f"OPEN {target.upper()}",
                    "reason": f"Counter 1 queue has reached {max_q} customers and wait time is {max_wait:.1f}s. Opening {target} immediately prevents checkout stall.",
                    "data": {"queue": max_q, "wait_time_sec": max_wait, "counter": target},
                    "timestamp": iso_now,
                    "status": "ACTIVE"
                })
        # Predictive proactive warning: queue is growing or crowd will flood counters in 8-10 min
        elif (max_q >= 3 or occupancy >= 12) and (pred_10m > occupancy + 5 or any(fc["growth_rate_per_min"] >= 0.5 for fc in open_counters)) and closed_counters:
            target = closed_counters[0]["name"]
            diff = pred_10m - occupancy
            bottleneck_eta = next((fc["time_to_congestion_min"] for fc in open_counters if fc["time_to_congestion_min"]), 8.0)
            alerts.append({
                "category": "QUEUE",
                "severity": "WARNING",
                "message": f"Queue congestion predicted within ~{int(bottleneck_eta)} minutes."
            })
            recommendations.append({
                "id": "rec_queue_prep_c3",
                "type": "QUEUE",
                "priority": "HIGH",
                "title": f"PREPARE {target.upper()} WITHIN 5 MINUTES",
                "reason": f"Queue is growing (+{open_counters[0]['growth_rate_per_min']:.1f}/min) and crowd forecast shows +{diff} shoppers in 10 minutes.",
                "data": {"predicted_occupancy_10m": pred_10m, "bottleneck_eta_min": bottleneck_eta},
                "timestamp": iso_now,
                "status": "ACTIVE"
            })

        # 3. Evaluate Inventory & Shelf Intelligence (Camera + POS Fusion)
        fused_inv = self.inventory_engine.get_inventory_fused(shelf_statuses)
        inv_risk_summary = self.inventory_engine.get_inventory_risk(shelf_statuses)
        inventory_risk = inv_risk_summary["overall_inventory_risk"]

        for item in fused_inv:
            stock = item["pos_inventory"]["current_stock"]
            rate = item["pos_inventory"]["sales_rate_per_hour"]
            hrs = item["estimated_stockout_hours"]
            name = item["name"]

            if item["risk_level"] == "CRITICAL":
                alerts.append({
                    "category": "INVENTORY",
                    "severity": "CRITICAL",
                    "message": f"OUT OF STOCK: '{name}' is completely depleted on shelf."
                })
                recommendations.append({
                    "id": f"rec_restock_{item['product_id']}",
                    "type": "INVENTORY",
                    "priority": "CRITICAL",
                    "title": f"RESTOCK {name.upper()}",
                    "reason": f"Product has 0 visible units on shelf '{item['shelf_id']}'. High lost-sales risk.",
                    "data": {"product_id": item["product_id"], "current_stock": 0},
                    "timestamp": iso_now,
                    "status": "ACTIVE"
                })
            elif item["risk_level"] == "HIGH":
                alerts.append({
                    "category": "INVENTORY",
                    "severity": "WARNING",
                    "message": f"LOW STOCK: '{name}' ({stock} left). Est. stock-out in ~{hrs} hrs."
                })
                recommendations.append({
                    "id": f"rec_restock_{item['product_id']}",
                    "type": "INVENTORY",
                    "priority": "HIGH",
                    "title": f"RESTOCK {name.upper()}",
                    "reason": f"Product has high demand velocity ({rate}/hr) and only {stock} units left. Stockout in ~{hrs:.1f} hours.",
                    "data": {"product_id": item["product_id"], "current_stock": stock, "stockout_hours": hrs},
                    "timestamp": iso_now,
                    "status": "ACTIVE"
                })

        # 4. Evaluate Staffing Intelligence
        if occupancy >= 15 and len(open_counters) < 2 and closed_counters:
            recommendations.append({
                "id": "rec_staff_cashier",
                "type": "STAFFING",
                "priority": "MEDIUM",
                "title": "DEPLOY 1 ADDITIONAL BILLING STAFF MEMBER",
                "reason": f"Store volume ({occupancy} shoppers) exceeds single-counter throughput threshold.",
                "data": {"occupancy": occupancy, "open_counters": len(open_counters)},
                "timestamp": iso_now,
                "status": "ACTIVE"
            })
        elif crowd_pred["trend"] == "RISING" and occupancy >= 10:
            recommendations.append({
                "id": "rec_staff_zone_a",
                "type": "STAFFING",
                "priority": "LOW",
                "title": "ASSIGN 1 STAFF MEMBER TO SHELF ZONE A",
                "reason": "Customer concentration and grocery aisle traffic is rising.",
                "data": {"occupancy": occupancy},
                "timestamp": iso_now,
                "status": "ACTIVE"
            })

        # 5. Default baseline recommendation
        if not recommendations:
            recommendations.append({
                "id": "rec_baseline_normal",
                "type": "SYSTEM",
                "priority": "INFO",
                "title": "MAINTAIN CURRENT STORE OPERATIONS",
                "reason": "Queue dwell times under 30s, shelf stock levels healthy, and crowd flow is stable.",
                "data": {},
                "timestamp": iso_now,
                "status": "ACTIVE"
            })

        # 6. Priority Ranking: CRITICAL > HIGH > MEDIUM > LOW > INFO
        priority_map = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
        recommendations.sort(key=lambda r: priority_map.get(r["priority"], 99))

        # Check acknowledged status and ensure action field is always populated
        for r in recommendations:
            if "action" not in r:
                r["action"] = r.get("title", "")
            if "title" not in r:
                r["title"] = r.get("action", "")
            if r["id"] in self.acknowledged_rec_ids or str(r["id"]) in self.acknowledged_rec_ids:
                r["status"] = "ACKNOWLEDGED"

        # Active (non-acknowledged) top recommendation
        active_recs = [r for r in recommendations if r["status"] == "ACTIVE"]
        primary = active_recs[0] if active_recs else recommendations[0]

        # 7. Compute Store Operational Status (NORMAL, WATCH, BUSY, CRITICAL)
        if queue_risk == "CRITICAL" or crowd_risk == "CRITICAL" or inventory_risk == "CRITICAL":
            store_status = "CRITICAL"
            main_reason = primary["reason"]
        elif queue_risk == "HIGH" or crowd_risk == "HIGH" or inventory_risk == "HIGH":
            store_status = "BUSY"
            main_reason = primary["reason"]
        elif queue_risk == "MEDIUM" or crowd_risk == "MEDIUM" or inventory_risk == "MEDIUM":
            store_status = "WATCH"
            main_reason = "Elevated customer dwell time or stock replenishment required."
        else:
            store_status = "NORMAL"
            main_reason = "Customer traffic is optimal and counters are operating smoothly."

        return {
            "timestamp": iso_now,
            "store_status": store_status,
            "main_reason": main_reason,
            "risks": {
                "crowd_risk": crowd_risk,
                "queue_risk": queue_risk,
                "inventory_risk": inventory_risk
            },
            "primary_action": primary,
            "all_recommendations": recommendations,
            "active_recommendations": active_recs,
            "queue_forecasting": queue_eval,
            "active_alerts": alerts,
            "crowd_prediction": crowd_pred
        }
