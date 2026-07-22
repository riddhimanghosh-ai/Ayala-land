"""
Portfolio-level views over the real contract set — powers the console's
Portfolio and Alerts screens. Not an agent tool (no LLM involved); this is the
same kind of pure-Python aggregation as tools/alerts.py, exposed directly via
the FastAPI server for fast, deterministic dashboard rendering.
"""

import re
from datetime import date

from contract_agent.config import DEMO_TODAY
from contract_agent.tools.contract_store import all_contracts

_TODAY = date.fromisoformat(DEMO_TODAY)

_BUSINESS_UNIT = {
    "Avida Land Corporation": "Avida",
    "Amaia Land Corporation": "Amaia",
    "Alveo Land Corporation": "Alveo",
    "Ayala Land Premier": "Ayala Land Premier",
    "Ayala Malls (Ayala Land, Inc.)": "Ayala Malls",
    "Ayala Malls (a division of Ayala Land, Inc.)": "Ayala Malls",
    "Ayala Land Offices (Ayala Land, Inc.)": "Ayala Land Offices",
    "Makati Development Corporation (MDC)": "MDC",
    "Ayala Land, Inc. — Corporate Technology": "Corporate Technology",
    "Ayala Land, Inc.": "Ayala Land (Corporate)",
}

# Role-based owners (not named individuals — we don't have real staff data).
_OWNER_BY_TYPE = {
    "Contract to Sell": "CSD / Title Team",
    "Vendor Service Agreement": "Procurement",
    "Construction Agreement": "Procurement / Construction",
    "Lease Agreement": "Legal / Commercial",
}

# Canonical review-team routing — matches the brief's named teams
# (legal / procurement / commercial), used by the review queue to decide
# whose inbox a drafted communication lands in.
TEAMS = {
    "legal": "Legal Team",
    "procurement": "Procurement",
    "commercial": "Commercial",
}

_TEAM_BY_TYPE = {
    "Contract to Sell": "legal",           # title-transfer issues escalate to Legal
    "Vendor Service Agreement": "procurement",
    "Construction Agreement": "procurement",
    "Lease Agreement": "commercial",
}


def team_for(c: dict) -> str:
    return _TEAM_BY_TYPE.get(c["type"], "legal")


_HIGH_RISK_MARKERS = ("expired", "passed", "missed", "breach", "arrears", "without")
_MED_RISK_MARKERS = ("delay", "exposure", "outstanding", "risk")


def business_unit(c: dict) -> str:
    return _BUSINESS_UNIT.get(c["ayala_entity"], c["ayala_entity"])


def owner_for(c: dict) -> str:
    return _OWNER_BY_TYPE.get(c["type"], "Legal")


def parse_value(price_str: str | None) -> tuple[float, bool]:
    """Return (amount_in_php, is_annual) parsed from strings like
    'PHP 42,000,000.00 per annum' or 'PHP 7,850,000.00'."""
    if not price_str:
        return 0.0, False
    m = re.search(r"PHP\s+([\d,]+\.\d{2})", price_str)
    amount = float(m.group(1).replace(",", "")) if m else 0.0
    return amount, "per annum" in price_str.lower()


def format_php(amount: float, is_annual: bool = False, short: bool = True) -> str:
    if amount <= 0:
        return "—"
    if short:
        if amount >= 1_000_000_000:
            label = f"₱{amount / 1_000_000_000:.2f}B"
        elif amount >= 1_000_000:
            label = f"₱{amount / 1_000_000:.1f}M"
        else:
            label = f"₱{amount:,.0f}"
    else:
        label = f"₱{amount:,.2f}"
    return f"{label}/yr" if is_annual else label


def risk_severity_flags(c: dict) -> list[dict]:
    out = []
    for f in c.get("risk_flags", []):
        low = f.lower()
        sev = "high" if any(k in low for k in _HIGH_RISK_MARKERS) else (
            "med" if any(k in low for k in _MED_RISK_MARKERS) else "low")
        out.append({"flag": f, "severity": sev})
    return out


def status_for(c: dict) -> str:
    flags = risk_severity_flags(c)
    if any(f["severity"] == "high" for f in flags):
        return "risk"
    exp = c.get("expiry_date")
    if exp:
        days_left = (date.fromisoformat(exp) - _TODAY).days
        if days_left <= 90:
            return "expiring"
    elif flags:
        return "expiring"
    return "active"


def table_row(c: dict) -> dict:
    amount, annual = parse_value(c.get("total_contract_price"))
    return {
        "id": c["id"],
        "party": c["counterparty"],
        "type": c["type"],
        "bu": business_unit(c),
        "value": amount,
        "value_label": format_php(amount, annual),
        "expiry_label": c.get("expiry_date") or "No fixed expiry",
        "status": status_for(c),
        "owner": owner_for(c),
    }


def portfolio_stats() -> dict:
    contracts = all_contracts()
    rows = [table_row(c) for c in contracts]

    total_value = sum(r["value"] for r in rows)
    expiring_90 = sum(1 for r in rows if r["status"] in ("expiring", "risk")
                       and r["expiry_label"] != "No fixed expiry"
                       and (date.fromisoformat(r["expiry_label"]) - _TODAY).days <= 90)
    at_risk = sum(1 for r in rows if r["status"] == "risk")

    by_bu: dict[str, int] = {}
    for r in rows:
        by_bu[r["bu"]] = by_bu.get(r["bu"], 0) + 1

    by_status: dict[str, int] = {"active": 0, "expiring": 0, "risk": 0}
    for r in rows:
        by_status[r["status"]] += 1

    return {
        "as_of": DEMO_TODAY,
        "active_contracts": len(rows),
        "expiring_90d": expiring_90,
        "at_risk": at_risk,
        "total_value_label": format_php(total_value, short=True),
        "counterparties": len({r["party"] for r in rows}),
        "by_business_unit": sorted(by_bu.items(), key=lambda x: -x[1]),
        "by_status": by_status,
        "contracts": sorted(rows, key=lambda r: r["id"]),
    }
