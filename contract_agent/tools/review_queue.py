"""
Review/approval queue — powers the /review screen.

When a drafted communication (from the Alerts tab's "Ask agent to draft
response") gets routed to a team, it lands here as a real, persisted item
rather than transient client-side state. A team member opens /review, sees
their pending items, and can approve & "send" (still no real email — this is
a synthetic demo — but the transition is genuinely tracked, not just a UI
toggle) or request edits.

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
    draft_text: str,
    team: str,
    requested_by: str = "Amicassa / Post-Sales",
) -> dict:
    """Create a new pending review item and return it."""
    item_id = uuid.uuid4().hex[:10]
    item = {
        "id": item_id,
        "contract_id": contract_id,
        "contract_title": contract_title,
        "team": team,
        "team_label": TEAMS.get(team, team),
        "draft_text": draft_text,
        "requested_by": requested_by,
        "status": "pending",
        "submitted_at": _now(),
        "resolved_at": None,
    }
    _QUEUE[item_id] = item
    return item


def list_queue(team: str | None = None) -> list[dict]:
    """List review items, optionally filtered to one team. Newest first."""
    items = list(_QUEUE.values())
    if team:
        items = [i for i in items if i["team"] == team]
    return sorted(items, key=lambda i: i["submitted_at"], reverse=True)


_SEED_ITEMS = [
    {
        "contract_id": "CTS-2023-0417",
        "contract_title": "Contract to Sell — Avida Towers Verte, Unit 21-C",
        "team": "legal",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(hours=19),
        "draft_text": (
            "**Recommended action.** Title transfer for [CTS-2023-0417] is running past our standard "
            "12-month SLA — Documentary Stamp Tax is paid and the file is awaiting the BIR eCAR. "
            "Buyer has raised this twice with Amicassa this month.\n\n"
            "**Draft response to buyer:** \"Thank you for your patience regarding the title transfer for "
            "your unit at Avida Towers Verte. Your Documentary Stamp Tax payment has been processed and "
            "your file is currently with the BIR for the electronic Certificate Authorizing Registration "
            "(eCAR). Based on current BIR processing times, we expect the eCAR within 4-6 weeks, after "
            "which we can proceed directly to Registry of Deeds transfer. We will proactively update you "
            "every two weeks until this is resolved.\"\n\n"
            "Legal should confirm whether an SLA exception notice is owed to the buyer given the delay."
        ),
    },
    {
        "contract_id": "VSA-2024-0071",
        "contract_title": "Vendor Service Agreement — Facilities & Engineering Services",
        "team": "procurement",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(hours=6),
        "draft_text": (
            "**Recommended action.** [VSA-2024-0071] is showing a service-level breach on response-time "
            "commitments this quarter. Recommend invoking the penalty clause and requesting a "
            "corrective-action plan.\n\n"
            "**Draft notice to vendor:** \"This notice is to formally advise that Facilities & Engineering "
            "Services has not met the response-time service levels specified in Article 2 of the above "
            "Agreement for the current quarter. In accordance with the Agreement, we are invoking the "
            "service-credit provision and request a written corrective-action plan within ten (10) "
            "Business Days, including root cause and remediation timeline.\"\n\n"
            "Procurement to confirm the exact service-credit percentage before this goes out."
        ),
    },
    {
        "contract_id": "CON-2022-0301",
        "contract_title": "MEPF Works Subcontract — Ayala Triangle Gardens Tower 2",
        "team": "procurement",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(hours=31),
        "draft_text": (
            "**Recommended action.** [CON-2022-0301] is now within the defects-liability period following "
            "completion. Recommend scheduling the joint walkthrough required before retention release.\n\n"
            "**Draft note to subcontractor:** \"Ayala Triangle Gardens Tower 2 MEPF works have entered the "
            "defects-liability window. Per the subcontract, we should schedule a joint inspection with "
            "PowerLine MEP Contractors within the next 30 days to log any outstanding punch-list items "
            "before the retention balance becomes releasable.\"\n\n"
            "Procurement to confirm inspection date and attendee list."
        ),
    },
    {
        "contract_id": "LSE-2022-0777",
        "contract_title": "Lease Agreement — Ayala Malls Anchor Tenant",
        "team": "commercial",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(days=1, hours=4),
        "draft_text": (
            "**Recommended action.** [LSE-2022-0777]'s renewal notice window opens shortly. Recommend "
            "confirming renewal intent with the tenant now to preserve negotiating runway.\n\n"
            "**Draft renewal-intent letter:** \"We are writing ahead of the renewal notice deadline under "
            "the above Lease Agreement to confirm your intent regarding renewal. Please advise within 15 "
            "Business Days whether you intend to exercise the renewal option so we may proceed with terms "
            "discussion in good time before expiry.\"\n\n"
            "Commercial to confirm proposed escalation rate before sending."
        ),
    },
    {
        "contract_id": "VSA-2023-0210",
        "contract_title": "Vendor Service Agreement — Landscaping & Grounds Maintenance",
        "team": "procurement",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(days=2, hours=3),
        "draft_text": (
            "**Recommended action.** [VSA-2023-0210] renewal notice deadline passed without a decision "
            "logged. Confirm intent directly with the vendor.\n\n"
            "**Draft note to vendor:** \"We would like to confirm whether Landscaping & Grounds Maintenance "
            "intends to renew the above Agreement on its current terms, given the notice window has now "
            "closed. Please respond within five (5) Business Days so we can either proceed with renewal "
            "documentation or begin transition planning.\""
        ),
        "resolution": ("sent", _ago(days=1, hours=20)),
    },
    {
        "contract_id": "CTS-2024-1188",
        "contract_title": "Contract to Sell — Amaia Scapes Cavite, Lot 14 Blk 7",
        "team": "legal",
        "requested_by": "Amicassa / Post-Sales",
        "submitted_at": _ago(days=3, hours=1),
        "draft_text": (
            "**Recommended action.** [CTS-2024-1188] buyer is 2 installments in arrears with Pag-IBIG "
            "take-out documents still outstanding. Draft below is a first collections notice.\n\n"
            "**Draft notice to buyer:** \"Our records show your account is currently in arrears by two (2) "
            "monthly installments. Please settle the outstanding balance within the grace period specified "
            "in your Contract to Sell to avoid cancellation proceedings under RA 6552. If you require "
            "assistance completing your Pag-IBIG loan take-out documentation, our Amicassa team is "
            "available to help.\"\n\n"
            "Legal flagged the tone as too severe for a first notice — requested a softer version "
            "emphasizing the assistance offer before any cancellation language."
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
            "draft_text": seed["draft_text"],
            "requested_by": seed["requested_by"],
            "status": status,
            "submitted_at": seed["submitted_at"],
            "resolved_at": resolved_at,
        }


def update_draft(item_id: str, draft_text: str) -> dict:
    """Let the reviewing team hand-edit a pending draft in place, e.g. after
    clicking 'Request edits' on their own item, or just tightening wording
    before approving. Only pending items are editable — resolved ones are
    a closed record of what was actually sent."""
    item = _QUEUE.get(item_id)
    if not item:
        return {"error": f"No review item found with id '{item_id}'."}
    if item["status"] != "pending":
        return {"error": "Only pending items can be edited."}
    item["draft_text"] = draft_text
    item["edited_at"] = _now()
    return item


def resolve_item(item_id: str, action: str) -> dict:
    """Approve-and-send or send-back-for-edits a pending review item."""
    item = _QUEUE.get(item_id)
    if not item:
        return {"error": f"No review item found with id '{item_id}'."}
    if action == "approve_send":
        item["status"] = "sent"
    elif action == "request_edits":
        item["status"] = "needs_edits"
    else:
        return {"error": f"Unknown action '{action}'."}
    item["resolved_at"] = _now()
    return item
