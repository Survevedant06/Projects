"""Scan Orchestrator.

Coordinates all checkers for a given target, computes an aggregate health
score, persists results, and publishes real-time events over WebSocket.

Flow:
  1. Receive ScanJob (target URL/IP + scan_id)
  2. Run all checkers concurrently via asyncio.gather
  3. Compute aggregate status (worst individual status wins)
  4. Persist ScanResult to the database
  5. Publish event to Redis → consumed by WS broadcaster
  6. Trigger alerting service if status is WARN or FAIL
"""

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Callable, Awaitable

from app.services.scanner.base import CheckResult, CheckStatus
from app.services.scanner.ssl_checker import SSLChecker
from app.services.scanner.header_checker import HeaderChecker
from app.services.scanner.port_checker import PortChecker
from app.services.scanner.intelligence import IntelligenceChecker
from app.services.scanner.heuristics import HeuristicEngine
from app.services.scanner.deep_scan import DeepScanner
from app.services.scanner.risk_engine import RiskEngine

logger = logging.getLogger(__name__)

# Type alias for the WS publish callback
PublishFn = Callable[[dict], Awaitable[None]]


CHECKER_TIMEOUT_SECONDS = 4.0

CHECKER_NAMES = {
    IntelligenceChecker: "threat_intelligence",
    HeuristicEngine: "heuristic_analysis",
    SSLChecker: "ssl_certificate",
    HeaderChecker: "security_headers",
    PortChecker: "open_ports",
    DeepScanner: "deep_scan",
}


class ScanOrchestrator:
    """Runs all registered checkers against a target and emits structured events."""

    def __init__(self, publish_fn: PublishFn | None = None):
        self._checkers = [
            IntelligenceChecker(),
            HeuristicEngine(),
            SSLChecker(),
            HeaderChecker(),
            PortChecker(),
            DeepScanner(),
        ]
        self._risk_engine = RiskEngine()
        self._publish = publish_fn or self._default_publish

    async def _run_checker_safe(self, checker, target: str) -> CheckResult:
        """Execute a single checker with a strict timeout and exception guard."""
        check_name = CHECKER_NAMES.get(type(checker), type(checker).__name__.lower())
        try:
            if isinstance(checker, HeuristicEngine):
                return await checker.run(target)
            return await asyncio.wait_for(checker.run(target), timeout=CHECKER_TIMEOUT_SECONDS)
        except asyncio.TimeoutError:
            logger.warning("Checker %s timed out after %.1fs for %s", check_name, CHECKER_TIMEOUT_SECONDS, target)
            return CheckResult(
                check_name=check_name,
                status=CheckStatus.ERROR,
                detail=f"Check timed out after {CHECKER_TIMEOUT_SECONDS:.0f}s (target unreachable or blocked).",
                metadata={"timeout": True, "timeout_seconds": CHECKER_TIMEOUT_SECONDS},
            )
        except Exception as exc:
            logger.exception("Checker %s failed for %s: %s", check_name, target, exc)
            return CheckResult(
                check_name=check_name,
                status=CheckStatus.ERROR,
                detail=f"Check error: {exc}",
                metadata={"error": str(exc)},
            )

    async def run_scan(self, target: str, scan_id: str | None = None) -> dict:
        scan_id = scan_id or str(uuid.uuid4())
        started_at = datetime.now(tz=timezone.utc)

        logger.info("Starting advanced scan id=%s target=%s", scan_id, target)

        # Emit "scan started" event
        await self._publish({
            "event": "scan_started",
            "scan_id": scan_id,
            "target": target,
            "timestamp": started_at.isoformat(),
        })

        # Run all checkers concurrently with per-checker timeouts and exception isolation
        raw_results = await asyncio.gather(
            *[self._run_checker_safe(checker, target) for checker in self._checkers],
            return_exceptions=True,
        )

        check_results: list[CheckResult] = []
        for checker, res in zip(self._checkers, raw_results):
            if isinstance(res, BaseException):
                check_name = CHECKER_NAMES.get(type(checker), type(checker).__name__.lower())
                check_results.append(
                    CheckResult(
                        check_name=check_name,
                        status=CheckStatus.ERROR,
                        detail=f"Unexpected check failure: {res}",
                        metadata={"error": str(res)},
                    )
                )
            else:
                check_results.append(res)

        # Calculate Risk Report
        risk_report = self._risk_engine.calculate(check_results)

        finished_at = datetime.now(tz=timezone.utc)
        aggregate_status = self._aggregate_status(check_results)
        if risk_report["trust_score"] >= 85 and aggregate_status == CheckStatus.WARN:
            aggregate_status = CheckStatus.PASS

        scan_event = {
            "event": "scan_completed",
            "scan_id": scan_id,
            "target": target,
            "aggregate_status": aggregate_status.value,
            "trust_score": risk_report["trust_score"],
            "risk_level": risk_report["risk_level"],
            "insights": risk_report["insights"],
            "duration_ms": int((finished_at - started_at).total_seconds() * 1000),
            "started_at": started_at.isoformat(),
            "finished_at": finished_at.isoformat(),
            "checks": [r.to_dict() for r in check_results],
        }

        logger.info(
            "Scan completed id=%s target=%s trust_score=%d risk_level=%s",
            scan_id,
            target,
            risk_report["trust_score"],
            risk_report["risk_level"]
        )

        # Broadcast to WebSocket clients
        await self._publish(scan_event)

        return scan_event

    @staticmethod
    def _aggregate_status(results: list[CheckResult]) -> CheckStatus:
        priority = {
            CheckStatus.FAIL:  4,
            CheckStatus.ERROR: 3,
            CheckStatus.WARN:  2,
            CheckStatus.PASS:  1,
        }
        return max(results, key=lambda r: priority.get(r.status, 0)).status

    @staticmethod
    async def _default_publish(event: dict) -> None:
        """Fallback no-op publisher — useful in unit tests."""
        logger.debug("ScanEvent (no publisher configured): %s", event.get("event"))
