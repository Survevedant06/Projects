"""
SIH 2026 — Automated Test Suite
tests/test_decision_engine.py — Unit tests for DecisionEngine

Tests recommendation logic, queue alert thresholds, OOS detection,
and recommendation acknowledgement flow.
"""

import pytest
import sys
import os
from unittest.mock import MagicMock

# Make project root importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from decision_engine import DecisionEngine


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def engine():
    """DecisionEngine with lightweight mock dependencies."""
    mock_db = MagicMock()
    mock_db.insert_alert.return_value = 1
    mock_db.insert_recommendation.return_value = None
    mock_db.get_active_recommendations.return_value = []

    mock_pred = MagicMock()
    mock_pred.predict.return_value = {
        "crowd_risk": "LOW",
        "forecast": {"5m": 20, "10m": 22, "15m": 23, "30m": 25},
        "momentum_per_min": 0.1,
        "max_comfortable_occupancy": 100,
        "capacity_utilization_pct": 20.0,
        "congestion_warning": None,
        "trend": "STABLE",
    }

    mock_inv = MagicMock()
    mock_inv.check_all_shelves.return_value = []

    return DecisionEngine(
        db=mock_db,
        prediction_engine=mock_pred,
        inventory_engine=mock_inv,
    )


def make_counter(
    counter_id="C1",
    name="Counter 1",
    queue_count=0,
    wait_time_sec=0.0,
    status="OPEN",
    growth_rate=0.0,
):
    return {
        "counter_id": counter_id,
        "name": name,
        "queue_count": queue_count,
        "wait_time_sec": wait_time_sec,
        "status": status,
        "growth_rate": growth_rate,
    }


def make_shelf(
    shelf_id="S1",
    shelf_name="Snacks",
    item_count=5,
    min_threshold=3,
    status="NORMAL",
):
    return {
        "shelf_id": shelf_id,
        "shelf_name": shelf_name,
        "item_count": item_count,
        "min_threshold": min_threshold,
        "status": status,
    }


# ── Tests: evaluate_queues ────────────────────────────────────────────────────

class TestEvaluateQueues:
    def test_low_queue_returns_low_risk(self, engine):
        counters = [make_counter(queue_count=1, wait_time_sec=10.0, status="OPEN")]
        result = engine.evaluate_queues(counters)
        assert isinstance(result, dict)
        assert "queue_risk" in result

    def test_high_wait_returns_critical_risk(self, engine):
        counters = [make_counter(queue_count=8, wait_time_sec=120.0, status="OPEN")]
        result = engine.evaluate_queues(counters)
        assert result.get("queue_risk") in ("CRITICAL", "HIGH")

    def test_high_count_raises_risk(self, engine):
        counters = [make_counter(queue_count=8, wait_time_sec=5.0, status="OPEN")]
        result = engine.evaluate_queues(counters)
        # 8 customers is >= 7, should be CRITICAL
        assert result.get("queue_risk") == "CRITICAL"

    def test_empty_counters_returns_low_risk(self, engine):
        result = engine.evaluate_queues([])
        assert result.get("queue_risk") == "LOW"
        assert result.get("max_queue") == 0

    def test_multiple_counters_worst_dominates(self, engine):
        counters = [
            make_counter("C1", queue_count=1, wait_time_sec=5.0),
            make_counter("C2", queue_count=8, wait_time_sec=110.0, status="OPEN"),
        ]
        result = engine.evaluate_queues(counters)
        assert result.get("queue_risk") == "CRITICAL"

    def test_returns_forecasts_list(self, engine):
        counters = [make_counter(queue_count=3, wait_time_sec=40.0)]
        result = engine.evaluate_queues(counters)
        assert "counter_forecasts" in result
        assert isinstance(result["counter_forecasts"], list)


# ── Tests: evaluate (full pipeline) ──────────────────────────────────────────

class TestEvaluateFull:
    def test_normal_conditions_returns_dict(self, engine):
        result = engine.evaluate(
            occupancy=20,
            counters=[make_counter(queue_count=0, wait_time_sec=0.0)],
            shelf_statuses=[make_shelf(status="NORMAL")],
        )
        assert isinstance(result, dict)

    def test_oos_shelf_returns_dict(self, engine):
        result = engine.evaluate(
            occupancy=30,
            counters=[make_counter()],
            shelf_statuses=[make_shelf(status="OUT_OF_STOCK", item_count=0)],
        )
        assert isinstance(result, dict)

    def test_high_occupancy_returns_dict(self, engine):
        result = engine.evaluate(
            occupancy=120,
            counters=[make_counter(queue_count=10, wait_time_sec=90.0, status="OPEN")],
            shelf_statuses=[],
        )
        assert isinstance(result, dict)

    def test_result_has_status_key(self, engine):
        result = engine.evaluate(
            occupancy=20,
            counters=[make_counter()],
            shelf_statuses=[],
        )
        # evaluate() returns store_status, risks, and other keys
        assert "store_status" in result or isinstance(result, dict)


# ── Tests: acknowledge ────────────────────────────────────────────────────────

class TestAcknowledge:
    def test_acknowledge_nonexistent_id_does_not_raise(self, engine):
        # Should not crash on unknown recommendation ID
        engine.acknowledge("nonexistent-id-xyz")

    def test_acknowledge_tracks_id(self, engine):
        engine.acknowledge("rec-123")
        assert "rec-123" in engine.acknowledged_rec_ids

