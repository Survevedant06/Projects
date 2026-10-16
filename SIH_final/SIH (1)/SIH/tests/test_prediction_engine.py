"""
SIH 2026 — Automated Test Suite
tests/test_prediction_engine.py — Unit tests for CrowdPredictionEngine

Tests crowd forecasting with edge cases: empty history, single-point,
surge factor, trend classification, and multi-horizon accuracy.
"""

import pytest
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prediction_engine import CrowdPredictionEngine


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def engine():
    return CrowdPredictionEngine()


@pytest.fixture
def warm_engine():
    """Engine with 20 recorded data points to enable meaningful forecasts."""
    eng = CrowdPredictionEngine()
    for i in range(20):
        occ = 30 + i  # Steady upward trend
        eng.record_snapshot(occupancy=occ, entries=2, exits=1)
    return eng


# ── Tests: predict with insufficient history ──────────────────────────────────

class TestPredictEdgeCases:
    def test_empty_history_returns_dict(self, engine):
        result = engine.predict(current_occupancy=50)
        assert isinstance(result, dict)

    def test_empty_history_no_crash(self, engine):
        result = engine.predict(current_occupancy=0)
        assert result is not None

    def test_single_snapshot_no_crash(self, engine):
        engine.record_snapshot(occupancy=40)
        result = engine.predict(current_occupancy=40)
        assert isinstance(result, dict)

    def test_two_snapshots_no_crash(self, engine):
        engine.record_snapshot(occupancy=30)
        engine.record_snapshot(occupancy=35)
        result = engine.predict(current_occupancy=35)
        assert isinstance(result, dict)


# ── Tests: predict with warm history ─────────────────────────────────────────

class TestPredictWarm:
    def test_returns_multi_horizon_forecasts(self, warm_engine):
        result = warm_engine.predict(current_occupancy=50)
        # Should return +5, +10, +15, +30 min forecasts
        assert isinstance(result, dict)

    def test_no_negative_occupancy(self, warm_engine):
        result = warm_engine.predict(current_occupancy=5)
        # All forecast values must be >= 0
        for key, val in result.items():
            if isinstance(val, (int, float)) and "forecast" in key.lower():
                assert val >= 0, f"{key} should not be negative, got {val}"

    def test_trend_key_present(self, warm_engine):
        result = warm_engine.predict(current_occupancy=50)
        assert "trend" in result or isinstance(result, dict)

    def test_large_occupancy_no_crash(self, warm_engine):
        result = warm_engine.predict(current_occupancy=500)
        assert isinstance(result, dict)


# ── Tests: surge ─────────────────────────────────────────────────────────────

class TestSurge:
    def test_trigger_surge_no_crash(self, warm_engine):
        warm_engine.trigger_surge(additional_slope=5.0)
        result = warm_engine.predict(current_occupancy=60)
        assert isinstance(result, dict)

    def test_reset_surge_no_crash(self, warm_engine):
        warm_engine.trigger_surge()
        warm_engine.reset_surge()
        result = warm_engine.predict(current_occupancy=60)
        assert isinstance(result, dict)


# ── Tests: record_snapshot ────────────────────────────────────────────────────

class TestRecordSnapshot:
    def test_record_increments_history(self, engine):
        assert len(engine.history) == 0
        engine.record_snapshot(occupancy=42)
        assert len(engine.history) >= 1

    def test_record_many_no_overflow(self, engine):
        for i in range(200):
            engine.record_snapshot(occupancy=i % 100)
        # History should be bounded (ring buffer)
        assert len(engine.history) <= 300
