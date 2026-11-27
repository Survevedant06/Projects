from typing import List, Dict, Any
from app.services.scanner.base import CheckResult, CheckStatus

class RiskEngine:
    """
    The brain of SentryStream.
    Calculates Trust Score (0-100) and Risk Level across weighted security categories:
      - Threat Intelligence + Phishing Heuristics: 50 pts
      - SSL/TLS & HTTPS Validity:                  25 pts
      - Network & Deep Scan (Ports + DOM):         15 pts
      - HTTP Security Headers:                     10 pts (capped)
    """

    def calculate(self, results: List[CheckResult]) -> Dict[str, Any]:
        by_name = {r.check_name: r for r in results}
        insights: List[str] = []

        for res in results:
            if res.status != CheckStatus.PASS:
                if res.status == CheckStatus.FAIL:
                    insights.append(f"CRITICAL: {res.detail}")
                else:
                    insights.append(f"ADVISORY: {res.detail}")

        # 1. Threat Intelligence + Phishing Heuristics (50 pts)
        ti = by_name.get("threat_intelligence")
        heur = by_name.get("heuristic_analysis")
        ti_heur_penalty = 0
        if (ti and ti.status == CheckStatus.FAIL) or (heur and heur.status == CheckStatus.FAIL):
            ti_heur_penalty = 50
        else:
            if ti and ti.status == CheckStatus.WARN:
                ti_heur_penalty += 15
            if heur and heur.status == CheckStatus.WARN:
                ti_heur_penalty += min(heur.weight or 15, 25)
            ti_heur_penalty = min(ti_heur_penalty, 50)

        # 2. SSL/TLS & HTTPS Validity (25 pts)
        ssl_res = by_name.get("ssl_certificate")
        ssl_penalty = 0
        if ssl_res:
            if ssl_res.status == CheckStatus.FAIL:
                ssl_penalty = 25
            elif ssl_res.status == CheckStatus.WARN:
                ssl_penalty = min(ssl_res.weight or 15, 20)
            elif ssl_res.status == CheckStatus.ERROR:
                ssl_penalty = 20

        # 3. Network & Deep Scan (15 pts)
        ports_res = by_name.get("open_ports")
        deep_res = by_name.get("deep_scan")
        net_penalty = 0
        if ports_res:
            if ports_res.status == CheckStatus.FAIL:
                net_penalty += 10
            elif ports_res.status == CheckStatus.WARN:
                net_penalty += 5
            elif ports_res.status == CheckStatus.ERROR:
                net_penalty += 3
        if deep_res:
            if deep_res.status == CheckStatus.FAIL:
                net_penalty += 10
            elif deep_res.status == CheckStatus.WARN:
                net_penalty += 4
            elif deep_res.status == CheckStatus.ERROR:
                net_penalty += 3
        net_penalty = min(net_penalty, 15)

        # 4. HTTP Security Headers (10 pts max)
        hdr_res = by_name.get("security_headers")
        hdr_penalty = 0
        if hdr_res:
            if hdr_res.status == CheckStatus.ERROR:
                hdr_penalty = 3
            else:
                hdr_penalty = min(hdr_res.weight, 10)

        total_penalties = ti_heur_penalty + ssl_penalty + net_penalty + hdr_penalty
        trust_score = max(0, 100 - total_penalties)

        # Heuristic or TI FAIL always forces Critical risk and score < 30
        ti_or_heur_failed = bool(
            (heur and heur.status == CheckStatus.FAIL)
            or (ti and ti.status == CheckStatus.FAIL)
        )
        if ti_or_heur_failed:
            trust_score = min(trust_score, 25)

        risk_level = "Low"
        if ti_or_heur_failed or trust_score < 30:
            risk_level = "Critical"
        elif trust_score < 60:
            risk_level = "High"
        elif trust_score < 85:
            risk_level = "Medium"

        return {
            "trust_score": trust_score,
            "risk_level": risk_level,
            "insights": insights,
            "total_penalties": total_penalties,
        }
