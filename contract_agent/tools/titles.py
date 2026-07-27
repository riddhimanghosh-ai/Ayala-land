"""
Tools for the Title-Status agent — post-sales title & turnover tracking.

This is what powers the buyer-facing portal and the Amicassa CSD console:
'where is my title', 'is my unit turned over', 'what's my payment status'.
"""

from datetime import date, timedelta

from contract_agent.config import DEMO_TODAY
from contract_agent.tools.contract_store import (
    all_contracts, find_by_counterparty, get_contract,
)
from contract_agent.tools.drafts import _recipient
from contract_agent.tools.portfolio import parse_value

_DEMO_TODAY = date.fromisoformat(DEMO_TODAY)

# The full internal title-transfer pipeline, by group-company system. Each step
# "completes" once the contract reaches the given stage index (see
# _TITLE_STAGE_ORDER). This drives the Amicassa CSD full-trace view; the buyer
# sees a simplified subset.
_PIPELINE_STEPS = [
    ("Reservation & booking", "Avida Sales", 0),
    ("Contract to Sell executed", "Amicassa · Docs", 0),
    ("Full payment posted", "Amicassa · B&C", 1),
    ("Deed of Absolute Sale executed & notarized", "Amicassa · Docs", 1),
    ("CGT & DST paid", "Amicassa · Taxes", 1),
    ("Certificate Authorizing Registration issued", "BIR RDO", 2),
    ("Lodged for CCT issuance", "Registry of Deeds", 3),
    ("CCT release & annotation", "Registry of Deeds", 3),
    ("Title forwarded to mortgagee bank", "Bank", 3),
]


def _pipeline_dates(eff: date, done_count: int) -> list[str]:
    """Plausible, chronological dates for the done steps — linearly spaced from
    the effective date to three weeks before 'today'."""
    if done_count <= 0:
        return []
    end = _DEMO_TODAY - timedelta(days=21)
    span = max(1, (end - eff).days)
    return [(eff + timedelta(days=int(span * i / max(1, done_count - 1)))).isoformat()
            for i in range(done_count)]


def title_pipeline(c: dict) -> dict:
    """Build the buyer-facing + internal full-trace title pipeline for a CTS."""
    stage = c.get("title_transfer_stage", "")
    idx = _TITLE_STAGE_ORDER.index(stage) if stage in _TITLE_STAGE_ORDER else 0
    eff = date.fromisoformat(c["effective_date"]) if c.get("effective_date") else _DEMO_TODAY - timedelta(days=900)

    done_count = sum(1 for (_, _, t) in _PIPELINE_STEPS if idx >= t)
    done_dates = _pipeline_dates(eff, done_count)

    internal, di, current_marked = [], 0, False
    for label, system, t in _PIPELINE_STEPS:
        done = idx >= t
        if done:
            state, when = "done", done_dates[di] if di < len(done_dates) else None
            di += 1
        elif not current_marked:
            state, when, current_marked = "current", "current stage", True
        else:
            state, when = "todo", "Est. Aug–Sep 2026"
        internal.append({"label": label, "system": system, "date": when, "state": state})

    # Buyer-facing simplified steps (friendlier language, fewer rows).
    def st(done, cur=False):
        return "done" if done else ("current" if cur else "todo")
    buyer_steps = [
        {"label": "Deed of Absolute Sale signed & notarized", "state": st(idx >= 1)},
        {"label": "Sale taxes paid (CGT & DST)", "state": st(idx >= 1)},
        {"label": "BIR clearance issued (eCAR / CAR)", "state": st(idx >= 2)},
        {"label": "With the Registry of Deeds — your title is being issued", "state": st(idx >= 3, idx == 2)},
        {"label": "Title released to you", "state": st(idx >= 3, idx == 2 and False)},
    ]

    fully_paid = "fully paid" in (c.get("amortization_status") or "").lower()
    if idx >= 3:
        note = "Title released. The owner's duplicate certificate is ready for release; no further action needed."
    elif idx == 2:
        note = ("No action needed from the buyer. Registry of Deeds median release is ~7 weeks; this file is "
                "on track. If the title is not released on time, the agent flags it for Registry follow-up "
                "automatically and notifies Docs & Titling.")
    elif idx == 1:
        note = ("Awaiting BIR eCAR — the longest single step. The agent is monitoring; once released, the file "
                "moves straight to the Registry of Deeds. No buyer action required.")
    else:
        note = ("Title processing begins once full payment is posted. The agent will start the workflow "
                "automatically when the account is settled.")

    grounded = [f"CTS {c['id']}"]
    if c.get("tct_number") and "TCT" in c["tct_number"]:
        grounded.append(c["tct_number"].replace("TCT No. ", "eCAR ") if idx >= 2 else c["tct_number"])
    if idx >= 2:
        grounded.append(f"RD receipt {eff.year + 4}-{(hash(c['id']) % 90000):05d}")

    return {
        "buyer_steps": buyer_steps,
        "internal_steps": internal,
        "agent_note": note,
        "fully_paid": fully_paid,
        "grounded": grounded,
        "resolved": idx >= 1,   # level-1 resolvable without legal escalation
    }


def _title_view(c: dict) -> dict:
    return {
        "contract_id": c["id"],
        "buyer": c["counterparty"],
        "project": c.get("project"),
        "unit": c.get("unit"),
        "effective_date": c.get("effective_date"),
        "total_contract_price": c.get("total_contract_price"),
        "amortization_monthly": c.get("amortization_monthly"),
        "amortization_status": c.get("amortization_status"),
        "next_payment_due": c.get("next_payment_due"),
        "turnover_status": c.get("turnover_status"),
        "title_status": c.get("title_status"),
        "tct_number": c.get("tct_number"),
        "title_transfer_stage": c.get("title_transfer_stage"),
    }


def get_title_status(contract_id: str) -> dict:
    """Get the title-transfer, turnover, and payment status for a buyer contract.

    Use this for post-sales buyer questions: 'where is my title', 'has my unit
    been turned over', 'what stage is the transfer at', 'when is my next
    payment'.

    Args:
        contract_id: The Contract-to-Sell reference, e.g. 'CTS-2023-0417'.
    """
    c = get_contract(contract_id)
    if not c:
        return {"error": f"No contract found with id '{contract_id}'."}
    if c.get("type") != "Contract to Sell":
        return {"error": f"{contract_id} is a {c.get('type')}, not a buyer Contract to Sell."}
    return _title_view(c)


def find_buyer_contracts(buyer_name: str) -> dict:
    """Look up a buyer's contract(s) by name (for CSD agents helping a caller).

    Use this when a buyer identifies themselves by name rather than a contract
    number. Returns matching Contracts to Sell with their title/turnover status.

    Args:
        buyer_name: Full or partial buyer name, e.g. 'Santos'.
    """
    matches = [c for c in find_by_counterparty(buyer_name)
               if c.get("type") == "Contract to Sell"]
    if not matches:
        return {"error": f"No buyer contract found matching '{buyer_name}'."}
    return {"count": len(matches), "contracts": [_title_view(c) for c in matches]}


# ---------------------------------------------------------------------------
#  Non-agent helpers — power the CSD buyer directory and Buyer "My Property"
#  screens directly (no LLM involved, instant, same pattern as portfolio.py).
# ---------------------------------------------------------------------------

_TITLE_STAGE_ORDER = [
    "Awaiting full payment before title processing",
    "Documentary Stamp Tax paid; awaiting BIR eCAR",
    "eCAR released; awaiting Registry of Deeds annotation",
    "Complete",
]


def _payment_bucket(c: dict) -> str:
    amort = (c.get("amortization_status") or "").lower()
    if "arrears" in amort:
        return "arrears"
    if "fully paid" in amort:
        return "paid"
    return "current"


def _title_bucket(c: dict) -> str:
    stage = c.get("title_transfer_stage") or ""
    if stage == "Complete":
        return "complete"
    if stage == _TITLE_STAGE_ORDER[0]:  # "Awaiting full payment..." — hasn't actually started
        return "not_started"
    if stage in _TITLE_STAGE_ORDER:
        return "in_progress"
    return "not_started"


def all_buyer_contracts() -> dict:
    """Directory of every Contract-to-Sell (buyer) record, for the CSD console.

    Not an agent tool — plain Python, instant, powers the buyer directory
    table and its summary stats directly.
    """
    rows = []
    for c in all_contracts():
        if c.get("type") != "Contract to Sell":
            continue
        rows.append({
            **_title_view(c),
            "contract_price_php": parse_value(c.get("total_contract_price"))[0],
            "payment_bucket": _payment_bucket(c),
            "title_bucket": _title_bucket(c),
            "risk_flags": c.get("risk_flags", []),
        })
    return {
        "count": len(rows),
        "arrears_count": sum(1 for r in rows if r["payment_bucket"] == "arrears"),
        "title_in_progress_count": sum(1 for r in rows if r["title_bucket"] == "in_progress"),
        "title_complete_count": sum(1 for r in rows if r["title_bucket"] == "complete"),
        "buyers": sorted(rows, key=lambda r: r["contract_id"]),
    }


def buyer_full_detail(contract_id: str) -> dict:
    """Full 'My Property' detail for one buyer contract — contract terms,
    payment schedule, title-transfer stage as a step tracker, and the clauses
    most relevant to a buyer. Powers the Buyer Portal directly (no LLM)."""
    c = get_contract(contract_id)
    if not c or c.get("type") != "Contract to Sell":
        return {"error": f"No buyer contract found with id '{contract_id}'."}

    stage = c.get("title_transfer_stage", "")
    stage_idx = _TITLE_STAGE_ORDER.index(stage) if stage in _TITLE_STAGE_ORDER else -1
    steps = [
        {"label": "Documentary Stamp Tax paid", "done": stage_idx >= 1},
        {"label": "BIR eCAR released", "done": stage_idx >= 2},
        {"label": "Registry of Deeds annotation", "done": stage_idx >= 3},
        {"label": "Title released to buyer", "done": stage == "Complete"},
    ]

    return {
        "contract_id": c["id"],
        "buyer": c["counterparty"],
        "project": c.get("project"),
        "unit": c.get("unit"),
        "effective_date": c.get("effective_date"),
        "total_contract_price": c.get("total_contract_price"),
        "payment_terms": c.get("payment_terms"),
        "amortization_monthly": c.get("amortization_monthly"),
        "amortization_status": c.get("amortization_status"),
        "next_payment_due": c.get("next_payment_due"),
        "turnover_status": c.get("turnover_status"),
        "title_status": c.get("title_status"),
        "tct_number": c.get("tct_number"),
        "title_transfer_stage": c.get("title_transfer_stage"),
        "title_steps": steps,
        "clauses": c.get("key_clauses", []),
        "risk_flags": c.get("risk_flags", []),
        "pipeline": title_pipeline(c),
    }


def buyer_documents(contract_id: str) -> dict:
    """The buyer's own document set for the 'My documents' section: the signed
    Contract to Sell (real PDF) plus the title-transfer papers the file has
    reached so far (eCAR, Registry receipt, title). Each entry says whether it
    is available yet and where to view it — all scoped to this one contract."""
    c = get_contract(contract_id)
    if not c or c.get("type") != "Contract to Sell":
        return {"error": f"No buyer contract found with id '{contract_id}'."}

    stage = c.get("title_transfer_stage", "")
    idx = _TITLE_STAGE_ORDER.index(stage) if stage in _TITLE_STAGE_ORDER else 0
    p = title_pipeline(c)

    docs = [{
        "kind": "cts", "label": "Contract to Sell", "ref": c["id"],
        "available": True, "url": f"/api/documents/{c['id']}",
    }]
    # Derive the title papers from the grounded record refs the pipeline built.
    for g in p["grounded"]:
        if g.startswith("eCAR"):
            docs.append({"kind": "ecar", "label": "BIR eCAR · Certificate Authorizing Registration",
                         "ref": g.replace("eCAR ", ""), "available": idx >= 1,
                         "url": f"/api/buyer/{c['id']}/paper/ecar"})
        elif g.startswith("RD receipt"):
            docs.append({"kind": "rd", "label": "Registry of Deeds · lodgement receipt",
                         "ref": g.replace("RD receipt ", ""), "available": idx >= 2,
                         "url": f"/api/buyer/{c['id']}/paper/rd"})
        elif g.startswith("TCT"):
            docs.append({"kind": "tct", "label": "Transfer / Condominium Certificate of Title",
                         "ref": g.replace("TCT No. ", ""), "available": idx >= 3,
                         "url": f"/api/buyer/{c['id']}/paper/tct"})
    return {"contract_id": c["id"], "documents": docs}


# Buyer-facing document types the portal can request on the buyer's behalf —
# a deterministic template is enough here (it's a routine internal task
# notification, not a persuasive external communication), so no LLM call.
_DOC_REQUEST_LABELS = {
    "soa": "Statement of Account",
    "title_copy": "Copy of Title / TCT",
    "full_payment_cert": "Certificate of Full Payment",
    "tax_declaration": "Tax Declaration",
}


def compose_document_request(contract_id: str, doc_type: str, note: str = "") -> dict:
    """Compose an internal task notification for a buyer's self-service
    document request, ready to route into the Review Queue. Legal reviews
    and forwards it to the Amicassa CSD desk that actually prepares the
    document — the same human-in-the-loop pattern as the buyer status-email
    flow, just for an inbound request instead of an outbound status update."""
    c = get_contract(contract_id)
    if not c or c.get("type") != "Contract to Sell":
        return {"error": f"No buyer contract found with id '{contract_id}'."}
    label = _DOC_REQUEST_LABELS.get(doc_type, doc_type)
    unit = c.get("unit") or "—"
    project = c.get("project") or ""
    body = (
        f"Buyer {c['counterparty']} ({c['id']}, {unit}{', ' + project if project else ''}) "
        f"has requested the following document via the Buyer Portal:\n\n"
        f"Document requested: {label}\n"
    )
    if note:
        body += f"Buyer's note: {note}\n"
    body += "\nPlease prepare this document and send it to the buyer, or follow up if more information is needed."
    return {
        "to": "csd@ayalaland.com.ph",
        "cc": "legal@ayalaland.com.ph",
        "subject": f"Document request — {label} ({c['id']})",
        "body": body,
    }


def compose_payment_nudge(contract_id: str) -> dict:
    """Compose a proactive amortization reminder for a buyer whose payment is
    due-soon or overdue — reduces how many Obligations quietly slip into
    'overdue' before anyone follows up. Deterministic template (a routine
    reminder needs no persuasion, so no LLM call), routed through Legal like
    every other buyer-facing communication."""
    c = get_contract(contract_id)
    if not c or c.get("type") != "Contract to Sell":
        return {"error": f"No buyer contract found with id '{contract_id}'."}
    salutation, _, to_email = _recipient(c["counterparty"], None)
    unit = c.get("unit") or "your unit"
    project = c.get("project") or ""
    where = f"{unit}{', ' + project if project else ''}"
    amort = c.get("amortization_monthly") or "your monthly amortization"
    due = c.get("next_payment_due")
    overdue = "arrears" in (c.get("amortization_status") or "").lower()

    if overdue:
        body = (
            f"Dear {salutation},\n\n"
            f"Our records show your account for {where} is currently in arrears. "
            f"Please settle the outstanding balance of {amort} at your earliest convenience to keep your "
            f"Contract to Sell in good standing and avoid it entering the statutory grace-period process "
            f"under RA 6552 (Maceda Law).\n\n"
            f"If you're facing difficulty completing payment, our Amicassa team can walk you through your "
            f"options — please reach out at your convenience.\n\n"
            f"Very truly yours,\n\nAmicassa Customer Service, on behalf of {project or 'Ayala Land'}."
        )
        subject = f"Account in arrears — {where} ({c['id']})"
    else:
        body = (
            f"Dear {salutation},\n\n"
            f"This is a friendly reminder that your next amortization payment of {amort} for {where} "
            f"is due on {due or 'the upcoming due date'}. Keeping your account current helps your Contract "
            f"to Sell stay on track toward title transfer.\n\n"
            f"If you've already made this payment, please disregard this reminder.\n\n"
            f"Very truly yours,\n\nAmicassa Customer Service, on behalf of {project or 'Ayala Land'}."
        )
        subject = f"Upcoming payment reminder — {where} ({c['id']})"

    return {"to": to_email, "cc": "legal@ayalaland.com.ph", "subject": subject, "body": body}


# Fields the synthetic-document renderer needs, in one place.
def buyer_paper_context(contract_id: str) -> dict | None:
    c = get_contract(contract_id)
    if not c or c.get("type") != "Contract to Sell":
        return None
    p = title_pipeline(c)
    refs = {"ecar": "", "rd": "", "tct": (c.get("tct_number") or "").replace("TCT No. ", "")}
    for g in p["grounded"]:
        if g.startswith("eCAR"):
            refs["ecar"] = g.replace("eCAR ", "")
        elif g.startswith("RD receipt"):
            refs["rd"] = g.replace("RD receipt ", "")
    return {
        "contract_id": c["id"], "buyer": c["counterparty"], "unit": c.get("unit"),
        "project": c.get("project"), "effective_date": c.get("effective_date"),
        "total_contract_price": c.get("total_contract_price"), "refs": refs,
    }
