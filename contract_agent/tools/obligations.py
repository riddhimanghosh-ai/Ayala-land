"""
Obligation extraction & tracking.

Field extraction answers "what does this contract say"; obligation tracking
answers "who owes what, by when, and is it done" — the difference between a
search box and contract-lifecycle management. Each obligation carries an owner,
a due date, and a live status derived from the contract's actual state, so the
portfolio can show what is met, due soon, or overdue. This is the substance
behind "nothing slips."

Deterministic (no LLM): obligations are derived from the structured record by
contract type. In production the same shape would be produced by the
Clause-Extraction agent reading the document, then tracked against systems of
record.
"""

from datetime import date

from contract_agent.config import DEMO_TODAY
from contract_agent.tools.contract_store import get_contract
from contract_agent.tools.obligation_overrides import get_override

_TODAY = date.fromisoformat(DEMO_TODAY)


def _status(due_iso: str | None, met: bool = False, overdue: bool = False) -> str:
    if met:
        return "met"
    if overdue:
        return "overdue"
    if not due_iso:
        return "pending"
    days = (date.fromisoformat(due_iso) - _TODAY).days
    if days < 0:
        return "overdue"
    if days <= 45:
        return "due-soon"
    return "upcoming"


def _flags(c: dict) -> str:
    return " ".join(c.get("risk_flags", [])).lower()


def get_obligations(contract_id: str) -> dict:
    """Return the tracked obligations for a contract: text, owner, due, status, basis."""
    c = get_contract(contract_id)
    if not c:
        return {"obligations": []}
    t = c.get("type")
    amort = (c.get("amortization_status") or "").lower()
    flags = _flags(c)
    stage = c.get("title_transfer_stage") or ""
    obs: list[dict] = []

    if t == "Contract to Sell":
        title_met = stage == "Complete"
        title_overdue = "exceeding" in flags or "past" in flags
        obs.append({
            "text": "Seller (through Amicassa) shall transfer title within 12 months of full payment.",
            "owner": "Amicassa · Title Team", "due": c.get("next_payment_due"),
            "status": _status(None, met=title_met, overdue=title_overdue),
            "basis": "Art. 3 — Title Transfer",
        })
        obs.append({
            "text": "Buyer shall keep monthly amortization current.",
            "owner": "Buyer", "due": c.get("next_payment_due"),
            "status": _status(c.get("next_payment_due"), overdue="arrears" in amort),
            "basis": "Art. 2 — Payment Terms",
        })
        if "pag-ibig" in (c.get("payment_terms") or "").lower():
            obs.append({
                "text": "Buyer shall complete Pag-IBIG loan take-out no later than 90 days before turnover.",
                "owner": "Buyer", "due": None,
                "status": _status(None, overdue="take-out" in flags or "outstanding" in flags),
                "basis": "Art. 3 — Pag-IBIG Take-out",
            })

    elif t == "Lease Agreement":
        obs.append({
            "text": "Lessor shall issue the renewal / non-renewal notice before the notice deadline.",
            "owner": "Legal · Commercial", "due": c.get("notice_deadline"),
            "status": _status(c.get("notice_deadline")),
            "basis": "Art. 12 — Renewal",
        })
        obs.append({
            "text": "Tenant shall pay monthly rent and CAM charges when due.",
            "owner": "Tenant", "due": None, "status": "met",
            "basis": "Art. 2 — Rent",
        })
        obs.append({
            "text": "CAM charges shall be re-based to prior-year actuals each renewal.",
            "owner": "Commercial", "due": None, "status": "upcoming",
            "basis": "Annex B — CAM",
        })

    elif t == "Vendor Service Agreement":
        sla_bad = "breach" in (c.get("sla_status") or "").lower() or "non-compliant" in (c.get("sla_status") or "").lower()
        obs.append({
            "text": "Vendor shall meet the committed service-level response times each period.",
            "owner": "Procurement · Vendor", "due": None,
            "status": _status(None, overdue=sla_bad),
            "basis": "Art. 2 — Service Levels",
        })
        obs.append({
            "text": "Ayala Land shall settle undisputed invoices within net 30 days.",
            "owner": "Finance", "due": None, "status": "met",
            "basis": "Art. 2 — Payment",
        })
        obs.append({
            "text": "Vendor shall maintain valid insurance certificates for the term.",
            "owner": "Procurement", "due": c.get("expiry_date"),
            "status": _status(c.get("expiry_date")),
            "basis": "Art. — Insurance",
        })

    elif t == "Construction Agreement":
        done = "completed" in (c.get("sla_status") or "").lower() or "defects" in (c.get("sla_status") or "").lower()
        obs.append({
            "text": "Contractor shall achieve completion by the contract completion date.",
            "owner": "Project Lead · MDC", "due": c.get("expiry_date"),
            "status": _status(c.get("expiry_date"), met=done),
            "basis": "Art. 2 — Completion",
        })
        obs.append({
            "text": "Retention (10%) shall be released after the defects-liability period.",
            "owner": "Procurement", "due": None,
            "status": "due-soon" if done else "upcoming",
            "basis": "Art. 2 — Retention",
        })
        obs.append({
            "text": "Contractor shall maintain the performance bond through completion.",
            "owner": "Procurement", "due": c.get("expiry_date"),
            "status": _status(c.get("expiry_date"), met=done),
            "basis": "Art. — Security",
        })

    # Universal governance obligation.
    obs.append({
        "text": "Both parties shall process personal data per the Data Privacy Act (RA 10173).",
        "owner": "Data Protection Officer", "due": None, "status": "met",
        "basis": "Art. — Data Privacy",
    })

    # Manual overrides win over the computed status — the computed status is
    # only as good as the synthetic narrative fields it's derived from, so a
    # user can correct it directly (see obligation_overrides.py).
    for o in obs:
        override = get_override(contract_id, o["basis"])
        if override:
            o["status"] = override["status"]
            o["manual_override"] = True
            o["override_set_by"] = override["set_by"]

    order = {"overdue": 0, "due-soon": 1, "pending": 2, "upcoming": 3, "met": 4}
    obs.sort(key=lambda o: order.get(o["status"], 5))
    counts = {k: sum(1 for o in obs if o["status"] == k) for k in order}
    return {"obligations": obs, "counts": counts}
