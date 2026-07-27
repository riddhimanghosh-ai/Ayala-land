"""
Review/approval queue — powers the /review screen.

When a drafted communication (from the Alerts tab's "Draft response", the
Ask · Q&A tab, or the buyer status-email flow) gets routed to a team, it
lands here as a real, persisted item rather than transient client-side
state. A team member opens /review, sees their pending items, can edit the
To/Cc/Subject/body, and either approve & send (which sends a real email via
Gmail SMTP — see tools/mailer.py) or request edits.

Storage is in-memory and resets when the server restarts — appropriate for
this POC; a production build would back this with a real datastore.
"""

import uuid
from datetime import datetime, timedelta, timezone

from contract_agent.tools.portfolio import TEAMS

_QUEUE: dict[str, dict] = {}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ago(**kwargs) -> str:
    return (datetime.now(timezone.utc) - timedelta(**kwargs)).isoformat(timespec="seconds")


def submit_for_review(
    contract_id: str,
    contract_title: str,
    team: str,
    to: str = "",
    cc: str = "",
    subject: str = "",
    body: str = "",
    requested_by: str = "Amicassa / Post-Sales",
    additional_approvers: list[str] | None = None,
) -> dict:
    """Create a new pending review item and return it.

    additional_approvers: extra team keys (beyond the primary `team`) that
    must also sign off before this item can be sent — e.g. a high-severity
    redline pushback that needs both Legal and Commercial to agree before it
    goes out. When given, the item carries an `approvals` list and `/send`
    is blocked until every entry in it is "approved"."""
    item_id = uuid.uuid4().hex[:10]
    approvals = None
    if additional_approvers:
        approver_teams = [team] + [t for t in additional_approvers if t != team]
        approvals = [
            {"team": t, "team_label": TEAMS.get(t, t), "status": "pending", "approved_at": None}
            for t in approver_teams
        ]
    item = {
        "id": item_id,
        "contract_id": contract_id,
        "contract_title": contract_title,
        "team": team,
        "team_label": TEAMS.get(team, team),
        "to": to,
        "cc": cc,
        "subject": subject,
        "body": body,
        "requested_by": requested_by,
        "status": "pending",
        "submitted_at": _now(),
        "resolved_at": None,
        "sent_via": None,
        "approvals": approvals,
    }
    _QUEUE[item_id] = item
    return item


def _teams_for(item: dict) -> list[str]:
    """Every team an item should appear under — just the primary team, or
    every team in its approval chain if it has one."""
    if item.get("approvals"):
        return [a["team"] for a in item["approvals"]]
    return [item["team"]]


def list_queue(team: str | None = None) -> list[dict]:
    """List review items, optionally filtered to one team. An item with a
    multi-team approval chain shows up for every team in that chain, not
    just its primary owner. Newest first."""
    items = list(_QUEUE.values())
    if team:
        items = [i for i in items if team in _teams_for(i)]
    return sorted(items, key=lambda i: i["submitted_at"], reverse=True)


def approve_item(item_id: str, team: str) -> dict:
    """Record one team's sign-off on a multi-approver item. Sending is still
    a separate, explicit step — this only marks that this team's approval is
    in, not that the item is sent."""
    item = _QUEUE.get(item_id)
    if not item:
        return {"error": f"No review item found with id '{item_id}'."}
    if item["status"] != "pending":
        return {"error": "Only pending items can be approved."}
    approvals = item.get("approvals")
    if not approvals:
        return {"error": "This item does not require multi-team approval."}
    entry = next((a for a in approvals if a["team"] == team), None)
    if not entry:
        return {"error": f"Team '{team}' is not part of this item's approval chain."}
    entry["status"] = "approved"
    entry["approved_at"] = _now()
    return item


def all_approved(item: dict) -> bool:
    approvals = item.get("approvals")
    return not approvals or all(a["status"] == "approved" for a in approvals)


def get_item(item_id: str) -> dict | None:
    return _QUEUE.get(item_id)


# Synthetic "notices@..."/"...@email.com" addresses below are fake, deliberately
# realistic-looking placeholders (same convention as tools/drafts.py) — a real
# send will fail against them unless a reviewer edits the To/Cc field first.
_SEED_ITEMS = [
    {
        "contract_id": "CTS-2023-0417",
        "contract_title": "Contract to Sell — Avida Towers Verte, Unit 21-C",
        "team": "legal",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(hours=19),
        "to": "maria.santos@email.com",
        "cc": "legal@ayalaland.com.ph",
        "subject": "Title Transfer Status — Avida Towers Verte, Unit 21-C (CTS-2023-0417)",
        "body": (
            "Dear Ms. Santos,\n\n"
            "Thank you for your patience regarding the title transfer for your unit at Avida Towers "
            "Verte. Your Documentary Stamp Tax payment has been processed and your file is currently "
            "with the BIR for the electronic Certificate Authorizing Registration (eCAR).\n\n"
            "Based on current BIR processing times, we expect the eCAR within 4-6 weeks, after which we "
            "can proceed directly to Registry of Deeds transfer. We will proactively update you every "
            "two weeks until this is resolved.\n\n"
            "Should you have any questions in the meantime, please don't hesitate to reach out to our "
            "Amicassa team.\n\n"
            "Very truly yours,\n\n"
            "Ma. Cristina Reyes\n"
            "Head of Legal — Ayala Land, Inc."
        ),
    },
    {
        "contract_id": "VSA-2024-0071",
        "contract_title": "Vendor Service Agreement — Facilities & Engineering Services",
        "team": "procurement",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(hours=6),
        "to": "notices@facilitiesengineering.com.ph",
        "cc": "procurement@ayalaland.com.ph",
        "subject": "Service-Level Breach Notice (VSA-2024-0071)",
        "body": (
            "Dear Sir/Madam,\n\n"
            "This notice is to formally advise that Facilities & Engineering Services has not met the "
            "response-time service levels specified in Article 2 of the above Agreement for the current "
            "quarter.\n\n"
            "In accordance with the Agreement, we are invoking the service-credit provision and request "
            "a written corrective-action plan within ten (10) Business Days, including root cause and "
            "remediation timeline.\n\n"
            "This notice is issued without prejudice to any other right or remedy available to Ayala "
            "Land, Inc. under the Agreement.\n\n"
            "Very truly yours,\n\n"
            "Rafael M. Ocampo\n"
            "Head of Procurement — Ayala Land, Inc."
        ),
    },
    {
        "contract_id": "CON-2022-0301",
        "contract_title": "MEPF Works Subcontract — Ayala Triangle Gardens Tower 2",
        "team": "procurement",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(hours=31),
        "to": "notices@powerlinemep.com.ph",
        "cc": "procurement@ayalaland.com.ph",
        "subject": "Defects-Liability Walkthrough — Ayala Triangle Gardens Tower 2 (CON-2022-0301)",
        "body": (
            "Dear Sir/Madam,\n\n"
            "Ayala Triangle Gardens Tower 2 MEPF works have now entered the defects-liability window "
            "under the above Subcontract.\n\n"
            "Per the Subcontract, we would like to schedule a joint inspection with PowerLine MEP "
            "Contractors within the next thirty (30) days to log any outstanding punch-list items before "
            "the retention balance becomes releasable.\n\n"
            "Kindly confirm your availability and the attendees from your side so we may finalize a "
            "date.\n\n"
            "Very truly yours,\n\n"
            "Rafael M. Ocampo\n"
            "Head of Procurement — Ayala Land, Inc."
        ),
    },
    {
        "contract_id": "LSE-2022-0777",
        "contract_title": "Lease Agreement — Ayala Malls Anchor Tenant",
        "team": "commercial",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(days=1, hours=4),
        "to": "notices@starviewcinemas.com.ph",
        "cc": "leasing@ayalamalls.com.ph",
        "subject": "Renewal Notice — Ayala Malls Feliz Anchor Lease (LSE-2022-0777)",
        "body": (
            "Dear Sir/Madam,\n\n"
            "We are writing ahead of the renewal notice deadline under the above Lease Agreement to "
            "confirm your intent regarding renewal.\n\n"
            "Please advise within fifteen (15) Business Days whether you intend to exercise the renewal "
            "option so we may proceed with terms discussion in good time before expiry.\n\n"
            "We look forward to your response.\n\n"
            "Very truly yours,\n\n"
            "Anna Gonzalez\n"
            "Commercial Director — Ayala Malls — Ayala Land, Inc."
        ),
    },
    {
        "contract_id": "VSA-2023-0210",
        "contract_title": "Vendor Service Agreement — Landscaping & Grounds Maintenance",
        "team": "procurement",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(days=2, hours=3),
        "to": "notices@landscapingservices.com.ph",
        "cc": "procurement@ayalaland.com.ph",
        "subject": "Renewal Intent Confirmation (VSA-2023-0210)",
        "body": (
            "Dear Sir/Madam,\n\n"
            "We would like to confirm whether Landscaping & Grounds Maintenance intends to renew the "
            "above Agreement on its current terms, given the notice window has now closed.\n\n"
            "Please respond within five (5) Business Days so we can either proceed with renewal "
            "documentation or begin transition planning.\n\n"
            "Very truly yours,\n\n"
            "Rafael M. Ocampo\n"
            "Head of Procurement — Ayala Land, Inc."
        ),
        "resolution": ("sent", _ago(days=1, hours=20)),
    },
    {
        "contract_id": "CTS-2024-1188",
        "contract_title": "Contract to Sell — Amaia Scapes Cavite, Lot 14 Blk 7",
        "team": "legal",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(days=3, hours=1),
        "to": "roberto.aquino@email.com",
        "cc": "legal@ayalaland.com.ph",
        "subject": "Account Status — Amaia Scapes Cavite, Lot 14 Blk 7 (CTS-2024-1188)",
        "body": (
            "Dear Mr. and Mrs. Aquino,\n\n"
            "Our records show your account is currently in arrears by two (2) monthly installments.\n\n"
            "Please settle the outstanding balance within the grace period specified in your Contract to "
            "Sell to avoid cancellation proceedings under RA 6552.\n\n"
            "If you require assistance completing your Pag-IBIG loan take-out documentation, our "
            "Amicassa team is available to help.\n\n"
            "Very truly yours,\n\n"
            "Ma. Cristina Reyes\n"
            "Head of Legal — Ayala Land, Inc."
        ),
        "resolution": ("needs_edits", _ago(hours=14)),
    },
]


def seed_demo_queue(force: bool = False) -> None:
    """Pre-populate the review queue with a few realistic in-flight items so
    the review screen isn't empty the moment the demo server starts — the
    live "Draft response" / routing flow still adds real items on top of these
    during the walkthrough.

    Args:
        force: when True, wipe the queue first and re-seed to the pristine
            demo state (used by the "Reset demo" control between walkthroughs).
    """
    if force:
        _QUEUE.clear()
    if _QUEUE:
        return  # already seeded or already has live items
    for seed in _SEED_ITEMS:
        item_id = uuid.uuid4().hex[:10]
        team = seed["team"]
        resolution = seed.get("resolution")
        status, resolved_at = (resolution[0], resolution[1]) if resolution else ("pending", None)
        _QUEUE[item_id] = {
            "id": item_id,
            "contract_id": seed["contract_id"],
            "contract_title": seed["contract_title"],
            "team": team,
            "team_label": TEAMS.get(team, team),
            "to": seed["to"],
            "cc": seed["cc"],
            "subject": seed["subject"],
            "body": seed["body"],
            "requested_by": seed["requested_by"],
            "status": status,
            "submitted_at": seed["submitted_at"],
            "resolved_at": resolved_at,
            "sent_via": "gmail_smtp" if status == "sent" else None,
            "approvals": None,
        }


def update_fields(item_id: str, **fields) -> dict:
    """Let the reviewing team hand-edit a pending item's To/Cc/Subject/body
    in place before sending. Only pending items are editable — resolved ones
    are a closed record of what was actually sent (or the decision made).

    If the item has a multi-team approval chain, any content change resets
    every approval back to pending — a team that signed off on one version
    of the letter shouldn't be treated as having approved a different one."""
    item = _QUEUE.get(item_id)
    if not item:
        return {"error": f"No review item found with id '{item_id}'."}
    if item["status"] != "pending":
        return {"error": "Only pending items can be edited."}
    changed = any(fields.get(key) is not None and fields[key] != item.get(key)
                  for key in ("to", "cc", "subject", "body"))
    if changed and item.get("approvals"):
        for a in item["approvals"]:
            a["status"] = "pending"
            a["approved_at"] = None
    for key in ("to", "cc", "subject", "body"):
        if key in fields and fields[key] is not None:
            item[key] = fields[key]
    item["edited_at"] = _now()
    return item


def resolve_item(item_id: str, action: str) -> dict:
    """Send-back-for-edits a pending review item. ('approve_send' now goes
    through mark_sent() after a real send succeeds — see app.py.)"""
    item = _QUEUE.get(item_id)
    if not item:
        return {"error": f"No review item found with id '{item_id}'."}
    if action == "request_edits":
        item["status"] = "needs_edits"
    else:
        return {"error": f"Unknown action '{action}'."}
    item["resolved_at"] = _now()
    return item


def mark_sent(item_id: str, sent_via: str) -> dict:
    """Record that an item was actually sent (called after mailer.send_email
    succeeds) — separate from resolve_item so a failed send never marks the
    item resolved."""
    item = _QUEUE.get(item_id)
    if not item:
        return {"error": f"No review item found with id '{item_id}'."}
    item["status"] = "sent"
    item["resolved_at"] = _now()
    item["sent_via"] = sent_via
    return item
