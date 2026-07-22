"""
Tools for the Renewal-Watcher agent.

Pure rules-based logic: date math and threshold checks against the pinned demo
'today'. No ML — this is deterministic business logic the agent invokes.
"""

from datetime import date

from contract_agent.config import DEMO_TODAY
from contract_agent.tools.contract_store import all_contracts

_TODAY = date.fromisoformat(DEMO_TODAY)


def _days_until(iso: str) -> int:
    return (date.fromisoformat(iso) - _TODAY).days


def contracts_expiring_within(days: int) -> dict:
    """Find contracts whose expiry/completion date falls within `days` from today.

    Use this for 'what's expiring soon', renewal pipelines, or upcoming
    deadlines. Also flags contracts that have ALREADY expired (negative days).

    Args:
        days: The look-ahead window in days, e.g. 90.
    """
    hits = []
    for c in all_contracts():
        exp = c.get("expiry_date")
        if not exp:
            continue
        left = _days_until(exp)
        if left <= days:
            hits.append({
                "id": c["id"],
                "title": c["title"],
                "counterparty": c["counterparty"],
                "expiry_date": exp,
                "days_until_expiry": left,
                "status": "EXPIRED" if left < 0 else "EXPIRING",
                "renewal_terms": c.get("renewal_terms"),
            })
    hits.sort(key=lambda h: h["days_until_expiry"])
    return {"as_of": DEMO_TODAY, "window_days": days, "count": len(hits), "results": hits}


def check_renewal_deadlines() -> dict:
    """Flag contracts whose renewal / non-renewal NOTICE deadline is near or missed.

    Critical for auto-renewing contracts: if the notice window passes, the
    contract silently renews. Use this for 'which renewal decisions are urgent'
    or 'did we miss any notice deadlines'.
    """
    alerts = []
    for c in all_contracts():
        nd = c.get("notice_deadline")
        if not nd:
            continue
        left = _days_until(nd)
        auto = "auto" in (c.get("renewal_terms") or "").lower()
        if left < 0:
            status = "MISSED" if auto else "PASSED"
            urgency = "HIGH"
        elif left <= 45:
            status = "URGENT"
            urgency = "HIGH"
        elif left <= 120:
            status = "UPCOMING"
            urgency = "MEDIUM"
        else:
            continue
        alerts.append({
            "id": c["id"],
            "title": c["title"],
            "notice_deadline": nd,
            "days_until_deadline": left,
            "auto_renewing": auto,
            "status": status,
            "urgency": urgency,
            "renewal_terms": c.get("renewal_terms"),
        })
    alerts.sort(key=lambda a: a["days_until_deadline"])
    return {"as_of": DEMO_TODAY, "count": len(alerts), "alerts": alerts}


def sla_breaches() -> dict:
    """List contracts with a breached or at-risk service level (SLA).

    Use this for 'which vendors are underperforming', 'any penalty clauses
    triggered', or SLA compliance reviews.
    """
    breaches = []
    for c in all_contracts():
        status = (c.get("sla_status") or "")
        low = status.lower()
        if any(k in low for k in ("breach", "at risk", "delayed", "without")):
            breaches.append({
                "id": c["id"],
                "title": c["title"],
                "counterparty": c["counterparty"],
                "sla": c.get("sla"),
                "sla_status": status,
            })
    return {"as_of": DEMO_TODAY, "count": len(breaches), "breaches": breaches}
