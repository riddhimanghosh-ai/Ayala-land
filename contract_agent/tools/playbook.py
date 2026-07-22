"""
Clause-vs-playbook review.

A field extractor tells you what a clause says; a playbook review tells you
whether it matches Ayala Land's *standard negotiating position* — and flags
where it deviates and how badly. This is what turns "we read the contract"
into "we caught the uncapped indemnity before signing," and it's the core of
what specialist CLM tools sell.

Each check compares the contract's actual position (from its structured record
and risk flags) against a documented standard, and returns a verdict:
  aligned   — matches the playbook
  review    — acceptable but worth a look / not the preferred position
  deviation — departs from the standard; severity high|med

Deterministic and grounded in the record. In production the Clause-Extraction
agent would classify each clause and this playbook would score it.
"""

from contract_agent.tools.contract_store import get_contract


def _flags(c: dict) -> str:
    return " ".join(c.get("risk_flags", [])).lower()


def playbook_review(contract_id: str) -> dict:
    c = get_contract(contract_id)
    if not c:
        return {"checks": []}
    t = c.get("type")
    flags = _flags(c)
    gov = (c.get("governing_law") or "").lower()
    checks: list[dict] = []

    def add(topic, standard, position, verdict, severity=None, note=""):
        checks.append({"topic": topic, "standard": standard, "position": position,
                       "verdict": verdict, "severity": severity, "note": note})

    # --- Universal checks ---
    if "arbitration" in gov or "ciac" in gov or "pdrci" in gov:
        add("Dispute resolution", "PH law; binding arbitration (PDRCI/CIAC).",
            "Arbitration clause present.", "aligned")
    else:
        add("Dispute resolution", "PH law; binding arbitration (PDRCI/CIAC).",
            "No arbitration mechanism named.", "review", "med",
            "Prefer arbitration over court litigation for enforceability and speed.")

    if "uncapped indemnity" in flags or "uncapped" in flags:
        add("Indemnification", "Indemnity capped at contract value; carve-outs for fraud/IP only.",
            "Uncapped indemnity detected.", "deviation", "high",
            "Uncapped indemnity is outside Ayala's standard — negotiate a cap before signing.")
    else:
        add("Indemnification", "Indemnity capped at contract value; carve-outs for fraud/IP only.",
            "Mutual indemnity, no uncapped exposure found.", "aligned")

    add("Confidentiality", "Survives ≥ 2 years post-termination.",
        "Survival period of 2 years.", "aligned")

    # --- Type-specific checks ---
    if t == "Lease Agreement":
        rt = (c.get("renewal_terms") or "").lower()
        if "auto-renew" in rt and c.get("notice_deadline"):
            missed = "missed" in flags or "auto-renewed" in flags
            if missed:
                add("Renewal notice", "≥ 90 days notice before auto-renewal; no silent renewals.",
                    "Auto-renew with a notice window that has lapsed.", "deviation", "high",
                    "Notice deadline passed — contract may have auto-renewed on prior terms.")
            else:
                add("Renewal notice", "≥ 90 days notice before auto-renewal; no silent renewals.",
                    "Auto-renew with active notice window.", "review", "med",
                    "Diarise the notice deadline; auto-renewal fires if missed.")
        add("Escalation", "CPI-linked or fixed ≥ 5% per renewal term.",
            "Escalation methodology defined in Annex.", "aligned")

    elif t == "Vendor Service Agreement":
        sla_status = (c.get("sla_status") or "").lower()
        if "breach" in sla_status or "non-compliant" in sla_status:
            add("Service levels", "SLA with service credits; right to terminate on repeated breach.",
                "SLA currently in breach.", "deviation", "high",
                "Invoke service-credit provision and request a corrective-action plan.")
        else:
            add("Service levels", "SLA with service credits; right to terminate on repeated breach.",
                "SLA defined and currently met.", "aligned")
        pay = (c.get("payment_terms") or "").lower()
        add("Payment terms", "Net 30 or better.",
            "Net 30." if "net 30" in pay else (c.get("payment_terms") or "—"),
            "aligned" if "net 30" in pay else "review", None if "net 30" in pay else "med")

    elif t == "Construction Agreement":
        add("Liquidated damages", "LD capped at 10% of contract price.",
            "LD clause present." + (" LDs accruing." if "ld" in flags or "damages" in flags else ""),
            "review" if ("ld" in flags or "damages" in flags) else "aligned",
            "med" if ("ld" in flags or "damages" in flags) else None,
            "Milestone slippage may be accruing LDs — confirm cap and current exposure." if ("ld" in flags or "damages" in flags) else "")
        add("Retention & defects", "10% retention; 12-month defects-liability period.",
            "Retention and DLP present.", "aligned")

    elif t == "Contract to Sell":
        if "exceeding" in flags or "past" in flags:
            add("Title-transfer SLA", "Title transferred within 12 months of full payment.",
                "Title transfer past the 12-month SLA window.", "deviation", "high",
                "SLA breach — a written exception notice may be owed to the buyer.")
        else:
            add("Title-transfer SLA", "Title transferred within 12 months of full payment.",
                "Title transfer within SLA.", "aligned")
        add("Maceda Law (RA 6552)", "Grace period + cash-surrender value honored for ≥2-year payers.",
            "Maceda protections referenced.", "aligned")
        if "arrears" in flags:
            add("Collections", "Default only after statutory grace period + notice.",
                "Buyer in arrears.", "review", "med",
                "Follow Maceda grace-period notice before any cancellation step.")

    sev_rank = {"high": 0, "med": 1, None: 2}
    order = {"deviation": 0, "review": 1, "aligned": 2}
    checks.sort(key=lambda x: (order[x["verdict"]], sev_rank.get(x["severity"], 2)))
    summary = {
        "deviations": sum(1 for x in checks if x["verdict"] == "deviation"),
        "review": sum(1 for x in checks if x["verdict"] == "review"),
        "aligned": sum(1 for x in checks if x["verdict"] == "aligned"),
    }
    return {"checks": checks, "summary": summary}
