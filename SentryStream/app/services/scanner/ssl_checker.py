"""SSL Certificate expiration checker.

Checks the TLS certificate for a given hostname and reports:
  - PASS  → certificate valid for > 30 days
  - WARN  → certificate valid for ≤ 30 days (expiring soon)
  - FAIL  → certificate expired
  - ERROR → could not connect or parse certificate
"""

import asyncio
import ssl
import socket
from datetime import datetime, timezone, timedelta

from app.services.scanner.base import BaseChecker, CheckResult, CheckStatus

# Threshold in days before expiry to trigger a WARN
EXPIRY_WARN_THRESHOLD_DAYS = 30


class SSLChecker(BaseChecker):
    """Asynchronously validates the SSL/TLS certificate for a hostname."""

    def __init__(self, timeout: float = 3.5):
        self._timeout = timeout

    async def run(self, target: str) -> CheckResult:
        hostname = self._extract_hostname(target)
        try:
            loop = asyncio.get_running_loop()
            cert_info = await asyncio.wait_for(
                loop.run_in_executor(
                    None, self._fetch_cert, hostname, self._timeout
                ),
                timeout=self._timeout,
            )
            return self._evaluate(hostname, cert_info)

        except asyncio.TimeoutError:
            return CheckResult(
                check_name="ssl_certificate",
                status=CheckStatus.ERROR,
                detail=f"Timed out connecting to {hostname}:443",
            )
        except ssl.SSLError as exc:
            return CheckResult(
                check_name="ssl_certificate",
                status=CheckStatus.FAIL,
                detail=f"SSL error: {exc}",
            )
        except (OSError, socket.gaierror) as exc:
            return CheckResult(
                check_name="ssl_certificate",
                status=CheckStatus.ERROR,
                detail=f"Connection error: {exc}",
            )

    # ── Private helpers ────────────────────────────────────────────────────

    @staticmethod
    def _extract_hostname(target: str) -> str:
        """Strip scheme and path so we get a bare hostname."""
        target = target.removeprefix("https://").removeprefix("http://")
        return target.split("/")[0].split(":")[0]

    @staticmethod
    def _fetch_cert(hostname: str, timeout: float = 3.5) -> dict:
        """Blocking TLS handshake — run inside a thread executor."""
        ctx = ssl.create_default_context()
        with socket.create_connection((hostname, 443), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as tls_sock:
                cert = tls_sock.getpeercert()
                cert["protocol"] = tls_sock.version()
                return cert

    @staticmethod
    def _evaluate(hostname: str, cert: dict) -> CheckResult:
        """Parse the notAfter date and decide PASS / WARN / FAIL."""
        not_after_str: str = cert.get("notAfter", "")
        if not not_after_str:
            return CheckResult(
                check_name="ssl_certificate",
                status=CheckStatus.ERROR,
                detail="Could not read certificate expiry date.",
            )

        # ssl module returns dates like: "Jan  1 12:00:00 2026 GMT"
        expiry = datetime.strptime(not_after_str, "%b %d %H:%M:%S %Y %Z")
        expiry = expiry.replace(tzinfo=timezone.utc)
        now = datetime.now(tz=timezone.utc)
        days_remaining = (expiry - now).days

        subject = dict(x[0] for x in cert.get("subject", []))
        issuer = dict(x[0] for x in cert.get("issuer", []))
        common_name = subject.get("commonName", hostname)
        issuer_name = issuer.get("organizationName", "Unknown Issuer")
        protocol = cert.get("protocol", "Unknown")

        metadata = {
            "hostname": hostname,
            "common_name": common_name,
            "issuer": issuer_name,
            "protocol": protocol,
            "expires_at": expiry.isoformat(),
            "days_remaining": days_remaining,
        }

        # 1. Expiry Check
        if days_remaining < 0:
            return CheckResult(
                check_name="ssl_certificate",
                status=CheckStatus.FAIL,
                weight=80,
                detail=f"Certificate EXPIRED {abs(days_remaining)} day(s) ago.",
                metadata=metadata,
            )
        
        # 2. Protocol Check (TLS 1.0/1.1 are deprecated)
        if protocol in ("TLSv1", "TLSv1.1"):
            return CheckResult(
                check_name="ssl_certificate",
                status=CheckStatus.FAIL,
                weight=40,
                detail=f"Deprecated protocol {protocol} in use. Upgrade to TLS 1.2+.",
                metadata=metadata,
            )

        if days_remaining <= EXPIRY_WARN_THRESHOLD_DAYS:
            return CheckResult(
                check_name="ssl_certificate",
                status=CheckStatus.WARN,
                weight=20,
                detail=f"Certificate expires in {days_remaining} day(s). Renew soon.",
                metadata=metadata,
            )

        return CheckResult(
            check_name="ssl_certificate",
            status=CheckStatus.PASS,
            detail=f"Valid {protocol} certificate by {issuer_name}. Expires in {days_remaining} days.",
            metadata=metadata,
        )
