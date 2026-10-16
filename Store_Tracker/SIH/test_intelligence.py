"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Test Suite: Intelligence Layer & Proactive Decision Engine (test_intelligence.py)

Tests:
1. CrowdPredictionEngine: momentum, +5/+10/+15/+30m forecasts, risk levels, explainability.
2. InventoryEngine: Camera + POS fusion, stock-out hours, demand classification, demand surge.
3. DecisionEngine: Multi-counter queue forecasting, counter opening, staffing, ranking, [ACKNOWLEDGE], store status.
4. Edge Cases: 0 shoppers, 0 queue, 0 stock, 0 sales rate, all counters open.
"""

import os
import time
import unittest
from edge_storage import LocalTelemetryDB
from prediction_engine import CrowdPredictionEngine
from inventory_engine import InventoryEngine
from decision_engine import DecisionEngine

TEST_DB_PATH = "test_telemetry.db"


class TestIntelligenceLayer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)
        cls.db = LocalTelemetryDB(db_path=TEST_DB_PATH)
        cls.inv_engine = InventoryEngine(cls.db)

    def setUp(self):
        self.pred_engine = CrowdPredictionEngine(max_store_capacity=100, max_comfortable_occupancy=60)
        self.dec_engine = DecisionEngine(self.db, self.pred_engine, self.inv_engine)

    @classmethod
    def tearDownClass(cls):
        try:
            if os.path.exists(TEST_DB_PATH):
                os.remove(TEST_DB_PATH)
        except Exception:
            pass

    # =========================================================================
    # 1. CROWD PREDICTION ENGINE TESTS
    # =========================================================================

    def test_01_crowd_baseline_prediction(self):
        """Validates crowd predictions with baseline data."""
        pred = self.pred_engine.predict(current_occupancy=10)
        self.assertIn("forecast", pred)
        self.assertEqual(pred["current_occupancy"], 10)
        self.assertIn("5m", pred["forecast"])
        self.assertIn("10m", pred["forecast"])
        self.assertIn("15m", pred["forecast"])
        self.assertIn("30m", pred["forecast"])
        self.assertIn(pred["crowd_risk"], ["LOW", "MEDIUM", "HIGH", "CRITICAL"])
        self.assertIn(pred["trend"], ["RISING", "FALLING", "STABLE"])
        self.assertIsNotNone(pred["data_quality"])

    def test_02_crowd_rising_momentum(self):
        """Simulates rapid influx to verify rising momentum and positive trend."""
        now = time.time()
        for i in range(10):
            self.pred_engine.record_snapshot(occupancy=10 + (i * 2), entries=10 + (i * 2), exits=2, timestamp=now - (10 - i))

        pred = self.pred_engine.predict(current_occupancy=28)
        self.assertEqual(pred["trend"], "RISING")
        self.assertGreater(pred["momentum_per_min"], 0)
        self.assertGreater(pred["forecast"]["10m"], 28)
        self.assertIn("shoppers/min", pred["explanation"])

    def test_03_crowd_critical_risk(self):
        """Validates critical risk detection when occupancy nears/exceeds capacity."""
        pred = self.pred_engine.predict(current_occupancy=65)
        self.assertEqual(pred["crowd_risk"], "CRITICAL")
        self.assertIsNotNone(pred["congestion_warning"])

    # =========================================================================
    # 2. INVENTORY & DEMAND INTELLIGENCE TESTS
    # =========================================================================

    def test_04_inventory_pos_camera_fusion(self):
        """Validates fusion of visual shelf fill % with POS database stock."""
        shelf_statuses = [
            {"shelf_id": "shelf_drinks_1", "fill_percentage": 20.0, "status": "LOW_STOCK"}
        ]
        fused = self.inv_engine.get_inventory_fused(shelf_statuses)
        self.assertIsInstance(fused, list)
        self.assertGreater(len(fused), 0)

        sample = fused[0]
        self.assertIn("camera_observation", sample)
        self.assertIn("pos_inventory", sample)
        self.assertIn("estimated_stockout_hours", sample)
        self.assertIn("risk_level", sample)
        self.assertIn("status", sample)

        matched = [f for f in fused if f["shelf_id"] == "shelf_drinks_1"]
        self.assertGreater(len(matched), 0)
        self.assertEqual(matched[0]["camera_observation"]["visual_fill_pct"], 20.0)

    def test_05_inventory_demand_spike_simulation(self):
        """Tests simulate_demand_increase multiplies sales velocity and marks HIGH demand."""
        self.inv_engine.simulate_demand_increase("sku_milk_1l", multiplier=2.0)
        products = self.inv_engine.get_inventory()
        milk = next(p for p in products if p["product_id"] == "sku_milk_1l")
        self.assertEqual(milk["demand_level"], "HIGH")
        self.assertGreater(milk["sales_rate_per_hour"], 5.0)

    def test_06_inventory_risk_summary(self):
        """Tests inventory risk calculation across the catalog."""
        risk_summary = self.inv_engine.get_inventory_risk()
        self.assertIn("overall_inventory_risk", risk_summary)
        self.assertIn("critical_skus_count", risk_summary)
        self.assertIn("urgent_replenishments", risk_summary)

    # =========================================================================
    # 3. DECISION ENGINE & MULTI-COUNTER FORECASTING TESTS
    # =========================================================================

    def test_07_queue_forecasting(self):
        """Validates queue growth rate, dwell timer, and +5m/+10m forecasts."""
        counters = [
            {"counter_id": "c1", "name": "Counter 1", "status": "OPEN", "queue_count": 4, "growth_rate": 0.5, "wait_time_sec": 60.0},
            {"counter_id": "c2", "name": "Counter 2", "status": "OPEN", "queue_count": 2, "growth_rate": 0.0, "wait_time_sec": 30.0},
            {"counter_id": "c3", "name": "Counter 3", "status": "CLOSED", "queue_count": 0, "growth_rate": 0.0, "wait_time_sec": 0.0}
        ]
        eval_res = self.dec_engine.evaluate_queues(counters)
        self.assertIn("queue_risk", eval_res)
        self.assertIn("counter_forecasts", eval_res)

        c1_forecast = eval_res["counter_forecasts"][0]
        self.assertGreaterEqual(c1_forecast["predicted_queue_5m"], 6)
        self.assertGreaterEqual(c1_forecast["predicted_queue_10m"], 8)
        self.assertIn(c1_forecast["growth_trend"], ["^", "↑"])

    def test_08_proactive_counter_recommendation(self):
        """Verifies that severe queue congestion triggers OPEN COUNTER 3 directive."""
        counters = [
            {"counter_id": "c1", "name": "Counter 1", "status": "OPEN", "queue_count": 7, "growth_rate": 0.4, "wait_time_sec": 95.0},
            {"counter_id": "c2", "name": "Counter 2", "status": "OPEN", "queue_count": 3, "growth_rate": 0.1, "wait_time_sec": 45.0},
            {"counter_id": "c3", "name": "Counter 3 (Standby)", "status": "CLOSED", "queue_count": 0, "growth_rate": 0.0, "wait_time_sec": 0.0}
        ]
        decision = self.dec_engine.evaluate(occupancy=25, counters=counters, shelf_statuses=[])
        primary = decision["primary_action"]

        self.assertEqual(primary["priority"], "CRITICAL")
        self.assertIn("OPEN", primary["action"])
        self.assertEqual(decision["store_status"], "CRITICAL")
        self.assertIn("queue", primary["reason"].lower())

    def test_09_recommendation_acknowledgment(self):
        """Verifies store manager [ACKNOWLEDGE] action works."""
        counters = [
            {"counter_id": "c1", "name": "Counter 1", "status": "OPEN", "queue_count": 6, "growth_rate": 0.3, "wait_time_sec": 90.0},
            {"counter_id": "c3", "name": "Counter 3", "status": "CLOSED", "queue_count": 0, "growth_rate": 0.0, "wait_time_sec": 0.0}
        ]
        decision1 = self.dec_engine.evaluate(occupancy=20, counters=counters, shelf_statuses=[])
        rec_id = decision1["primary_action"]["id"]
        self.assertEqual(decision1["primary_action"]["status"], "ACTIVE")

        self.dec_engine.acknowledge(rec_id)

        decision2 = self.dec_engine.evaluate(occupancy=20, counters=counters, shelf_statuses=[])
        matching_rec = next((r for r in decision2["all_recommendations"] if r["id"] == rec_id), None)
        self.assertIsNotNone(matching_rec)
        self.assertEqual(matching_rec["status"], "ACKNOWLEDGED")

    # =========================================================================
    # 4. EDGE CASE TESTS
    # =========================================================================

    def test_10_edge_case_zero_shoppers_zero_queue(self):
        """Validates handling of empty store without division by zero or errors."""
        self.inv_engine.restock_all()
        counters = [
            {"counter_id": "c1", "name": "Counter 1", "status": "OPEN", "queue_count": 0, "growth_rate": 0.0, "wait_time_sec": 0.0}
        ]
        decision = self.dec_engine.evaluate(occupancy=0, counters=counters, shelf_statuses=[])
        self.assertEqual(decision["store_status"], "NORMAL")
        self.assertEqual(decision["risks"]["crowd_risk"], "LOW")
        self.assertEqual(decision["risks"]["queue_risk"], "LOW")

    def test_11_edge_case_no_closed_counters(self):
        """Validates decision when all checkout counters are already OPEN."""
        counters = [
            {"counter_id": "c1", "name": "Counter 1", "status": "OPEN", "queue_count": 5, "growth_rate": 0.2, "wait_time_sec": 75.0},
            {"counter_id": "c2", "name": "Counter 2", "status": "OPEN", "queue_count": 4, "growth_rate": 0.2, "wait_time_sec": 60.0},
            {"counter_id": "c3", "name": "Counter 3", "status": "OPEN", "queue_count": 3, "growth_rate": 0.1, "wait_time_sec": 45.0}
        ]
        decision = self.dec_engine.evaluate(occupancy=30, counters=counters, shelf_statuses=[])
        self.assertIsNotNone(decision)
        recs = decision["all_recommendations"]
        for r in recs:
            if r["type"] == "QUEUE" and "OPEN" in r["action"]:
                self.fail(f"Unexpected open counter recommendation when all counters open: {r['action']}")


if __name__ == "__main__":
    unittest.main()
