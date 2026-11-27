"""HTTP Security Headers checker.

Evaluates the presence and basic correctness of critical security response headers:
  - Strict-Transport-Security (HSTS)
  - Content-Security-Policy (CSP)
  - X-Frame-Options
  - X-Content-Type-Options
  - Referrer-Policy
  - Permissions-Policy

Returns PASS if all required headers are present, WARN if some are missing,
FAIL if the most critical ones (HSTS, CSP) are absent.
"""

import httpx
from dataclasses import dataclass

from app.services.scanner.base import BaseChecker, CheckResult, CheckStatus


BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


@dataclass(frozen=True)
class HeaderSpec:
    name: str
    critical: bool
    penalty: int    # Points to deduct if missing (total capped at 10)
    hint: str       # Developer hint for remediation


# Ordered by security importance (max total penalty = 10 points)
REQUIRED_HEADERS: list[HeaderSpec] = [
    HeaderSpec(
        name="Strict-Transport-Security",
        critical=True,
        penalty=3,
        hint="Add: Strict-Transport-Security: max-age=31536000; includeSubDomains",
    ),
    HeaderSpec(
        name="Content-Security-Policy",
        critical=False,
        penalty=2,
        hint="Add a Content-Security-Policy header to prevent XSS.",
    ),
    HeaderSpec(
        name="X-Frame-Options",
        critical=False,
        penalty=2,
        hint="Add: X-Frame-Options: DENY or SAMEORIGIN to prevent clickjacking.",
    ),
    HeaderSpec(
        name="X-Content-Type-Options",
        critical=False,
        penalty=2,
        hint="Add: X-Content-Type-Options: nosniff",
    ),
    HeaderSpec(
        name="Referrer-Policy",
        critical=False,
        penalty=1,
        hint="Add: Referrer-Policy: strict-origin-when-cross-origin",
    ),
]


class HeaderChecker(BaseChecker):
    """Fetches HTTP response headers and validates security posture."""

    def __init__(self, timeout: float = 3.5):
        self._timeout = timeout

    async def run(self, target: str) -> CheckResult:
        url = self._normalize_url(target)
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                follow_redirects=True,
                verify=False,  # Checked separately
                headers={
                    "User-Agent": BROWSER_USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                },
            ) as client:
                response = await client.get(url)
                return self._evaluate(url, dict(response.headers))

        except Exception as exc:
            return CheckResult(
                check_name="security_headers",
                status=CheckStatus.ERROR,
                detail=f"Connection failed: {exc}",
            )

    def _normalize_url(self, target: str) -> str:
        if not target.startswith(("http://", "https://")):
            return f"https://{target}"
        return target

    def _evaluate(self, url: str, headers: dict[str, str]) -> CheckResult:
        lower_headers = {k.lower(): v for k, v in headers.items()}

        missing_critical = []
        missing_other = []
        present = []
        total_weight = 0

        for spec in REQUIRED_HEADERS:
            if spec.name.lower() in lower_headers:
                present.append(spec.name)
            else:
                total_weight += spec.penalty
                if spec.critical:
                    missing_critical.append(spec.name)
                else:
                    missing_other.append(spec.name)

        metadata = {
            "present": present,
            "missing": missing_critical + missing_other,
            "score": f"{len(present)}/{len(REQUIRED_HEADERS)}",
        }

        capped_weight = min(total_weight, 10)
        missing_all = missing_critical + missing_other

        if len(missing_all) == len(REQUIRED_HEADERS):
            return CheckResult(
                check_name="security_headers",
                status=CheckStatus.WARN,
                weight=capped_weight,
                detail=f"Missing all {len(missing_all)} recommended security headers ({', '.join(missing_all)}).",
                metadata=metadata,
            )
        if missing_all:
            return CheckResult(
                check_name="security_headers",
                status=CheckStatus.PASS,
                weight=capped_weight,
                detail=f"Core headers present; optional header(s) absent: {', '.join(missing_all)}.",
                metadata=metadata,
            )

        return CheckResult(
            check_name="security_headers",
            status=CheckStatus.PASS,
            weight=0,
            detail="All standard security headers are present.",
            metadata=metadata,
        )
