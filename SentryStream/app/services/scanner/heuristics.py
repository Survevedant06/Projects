import ipaddress
import math
import logging
import re
from urllib.parse import urlparse
from typing import Dict, Any, List, Tuple

from app.services.scanner.base import BaseChecker, CheckResult, CheckStatus

logger = logging.getLogger(__name__)

HIGH_RISK_TLDS = {
    "xyz", "top", "tk", "ml", "gq", "zip", "cf", "ga", "click", "work", "support", "mov", "buzz", "rest"
}

BRAND_DOMAINS: Dict[str, Tuple[str, ...]] = {
    "sbi": ("sbi.co.in", "onlinesbi.sbi", "onlinesbi.com", "sbi.bank.in"),
    "hdfc": ("hdfcbank.com", "hdfc.com"),
    "icici": ("icicibank.com",),
    "axis": ("axisbank.com",),
    "google": ("google.com", "google.co.in", "googleapis.com", "gstatic.com"),
    "microsoft": ("microsoft.com", "live.com", "outlook.com", "office.com", "azure.com"),
    "amazon": ("amazon.com", "amazon.in", "amazon.co.uk", "amazon.de"),
    "instagram": ("instagram.com",),
    "facebook": ("facebook.com", "fb.com"),
    "paypal": ("paypal.com",),
    "apple": ("apple.com", "icloud.com"),
    "netflix": ("netflix.com",),
}

PHISHING_KEYWORDS = (
    "login", "signin", "verify", "kyc", "banking", "secure", "confirm", "wallet", "suspend", "unlock", "update-account"
)

TYPOSQUAT_PATTERN = re.compile(
    r"(g00gle|am[a4]z[o0]n|p[a4]yp[a4]l|faceb00k|micr0s0ft|inst[a4]gr[a4]m|netfl[i1]x|app1e|sb[i1]-?login|hdfc-?login)",
    re.IGNORECASE,
)


class HeuristicEngine(BaseChecker):
    """
    Zero-Day Threat Detection Engine (100% offline lexical URL analysis).
    Detects brand impersonation, Punycode, raw IP hosts, @ masking,
    excessive subdomains/hyphens, high-risk TLDs, and high-entropy domains.
    """

    async def run(self, target: str) -> CheckResult:
        normalized = target if target.startswith(("http://", "https://")) else f"http://{target}"
        parsed = urlparse(normalized)
        hostname = (parsed.hostname or self._extract_hostname(target)).lower()
        netloc = parsed.netloc.lower()
        path_and_query = f"{parsed.path}?{parsed.query}".lower()
        labels = [lbl for lbl in hostname.split(".") if lbl]

        findings: List[str] = []
        total_weight = 0
        force_fail = False

        # 1. '@' URL Masking Check (e.g. https://google.com@evil.xyz)
        has_at_masking = "@" in netloc or parsed.username is not None
        if has_at_masking:
            findings.append("URL '@' authority masking detected")
            total_weight += 65
            force_fail = True

        # 2. Raw IP Host Check
        is_raw_ip = self._is_ip_address(hostname)
        if is_raw_ip:
            findings.append(f"Raw IP host ({hostname})")
            total_weight += 35

        # 3. Punycode / IDN Homograph Check (any label)
        is_punycode = any(lbl.startswith("xn--") for lbl in labels)
        if is_punycode:
            findings.append("IDN/Punycode (xn--) detected")
            total_weight += 55
            force_fail = True

        # 4. Brand Impersonation & Typosquatting Check
        impersonated_brand = self._check_brand_impersonation(hostname, path_and_query)
        has_typosquat = bool(TYPOSQUAT_PATTERN.search(hostname))
        if impersonated_brand:
            findings.append(f"Brand impersonation ({impersonated_brand})")
            total_weight += 65
            force_fail = True
        elif has_typosquat:
            findings.append("Potential typosquatting domain")
            total_weight += 60
            force_fail = True

        # 5. High-Risk TLD Check
        tld = labels[-1] if len(labels) >= 2 and not is_raw_ip else ""
        is_high_risk_tld = tld in HIGH_RISK_TLDS
        if is_high_risk_tld:
            findings.append(f"High-risk TLD (.{tld})")
            total_weight += 25

        # 6. Excessive Subdomains & Hyphens
        non_www_labels = [lbl for lbl in labels if lbl != "www"]
        excessive_subdomains = not is_raw_ip and len(non_www_labels) >= 4
        excessive_hyphens = hostname.count("-") >= 3
        if excessive_subdomains:
            findings.append(f"Excessive subdomains ({len(non_www_labels)} levels)")
            total_weight += 20
        if excessive_hyphens:
            findings.append(f"Excessive hyphens ({hostname.count('-')})")
            total_weight += 20

        # 7. Shannon Entropy Check
        entropy = self._calculate_shannon_entropy(hostname)
        if entropy > 4.2:
            findings.append(f"High entropy ({entropy:.2f})")
            total_weight += 30
        elif entropy > 3.8:
            findings.append(f"Elevated entropy ({entropy:.2f})")
            total_weight += 15

        # 8. Phishing Keywords (amplifies risk when combined with other signals)
        matched_keywords = [kw for kw in PHISHING_KEYWORDS if kw in hostname or kw in path_and_query]
        if matched_keywords and (is_raw_ip or is_high_risk_tld or excessive_subdomains or excessive_hyphens or impersonated_brand):
            findings.append(f"Phishing keywords ({', '.join(matched_keywords[:3])})")
            total_weight += 20

        if findings:
            status = CheckStatus.FAIL if (force_fail or total_weight >= 40) else CheckStatus.WARN
            return CheckResult(
                check_name="heuristic_analysis",
                status=status,
                weight=min(total_weight, 100),
                detail=f"Suspicious patterns found: {', '.join(findings)}",
                metadata={
                    "entropy": round(entropy, 3),
                    "is_punycode": is_punycode,
                    "is_raw_ip": is_raw_ip,
                    "has_at_masking": has_at_masking,
                    "impersonated_brand": impersonated_brand,
                    "typosquatting_detected": has_typosquat or bool(impersonated_brand),
                    "high_risk_tld": tld if is_high_risk_tld else None,
                    "findings": findings,
                },
            )

        return CheckResult(
            check_name="heuristic_analysis",
            status=CheckStatus.PASS,
            detail="Domain heuristics appear normal.",
            metadata={"entropy": round(entropy, 3), "is_punycode": False},
        )

    @staticmethod
    def _extract_hostname(target: str) -> str:
        target = target.removeprefix("https://").removeprefix("http://")
        host_part = target.split("/")[0].split("@")[-1]
        return host_part.split(":")[0]

    @staticmethod
    def _is_ip_address(hostname: str) -> bool:
        try:
            ipaddress.ip_address(hostname.strip("[]"))
            return True
        except ValueError:
            return False

    @staticmethod
    def _check_brand_impersonation(hostname: str, path_and_query: str) -> str | None:
        for brand, official_domains in BRAND_DOMAINS.items():
            # Skip if hostname is an official domain or subdomain of one
            if any(hostname == d or hostname.endswith(f".{d}") for d in official_domains):
                continue
            # Check if brand appears as a standalone token in hostname or path
            brand_re = re.compile(rf"(^|[^a-z0-9]){re.escape(brand)}([^a-z0-9]|$)")
            if brand_re.search(hostname) or (
                brand_re.search(path_and_query)
                and any(kw in path_and_query for kw in ("login", "verify", "secure", "kyc", "signin", "account"))
            ):
                return brand
        return None

    @staticmethod
    def _calculate_shannon_entropy(data: str) -> float:
        """Calculate Shannon entropy for a string."""
        if not data:
            return 0.0
        entropy = 0.0
        for x in set(data):
            p_x = data.count(x) / len(data)
            entropy += -p_x * math.log2(p_x)
        return entropy
