"""
Follow-ups — dated ticklers the CSD agent sets to re-check a stuck title file.

A follow-up is effectively a self-created alert: "come back to this contract on
this date and chase whoever is holding it up." It is set from the Buyer portal's
internal (CSD) panel and surfaces in the Alerts & Routing screen, so it lives in
the same place as every other date-driven signal instead of in transient
client-side state.

One active follow-up per contract (setting again updates it; clearing removes
it). Storage is in-memory and resets when the server restarts — the same POC
model as review_queue; a production build would back this with a real datastore.
"""

import uuid
from datetime import datetime, timedelta, timezone


# Keyed by contract_id so a file has at most one open follow-up at a time.
_FOLLOWUPS: dict[str, dict] = {}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def set_followup(
    contract_id: str,
    contract_title: str,
    due_date: str,
    due_label: str,
    reason: str,
    created_by: str = "Amicassa CSD",
) -> dict:
    """Create or update the follow-up for a contract and return it."""
    existing = _FOLLOWUPS.get(contract_id)
    item = {
        "id": existing["id"] if existing else uuid.uuid4().hex[:10],
        "contract_id": contract_id,
        "contract_title": contract_title or contract_id,
        "due_date": due_date,     # ISO yyyy-mm-dd — used for sorting
        "due_label": due_label,   # human, e.g. "14 Aug"
        "reason": reason,
        "created_by": created_by,
        "created_at": existing["created_at"] if existing else _now(),
        "updated_at": _now(),
    }
    _FOLLOWUPS[contract_id] = item
    return item


def clear_followup(contract_id: str) -> dict:
    """Remove the follow-up for a contract."""
    return {"cleared": bool(_FOLLOWUPS.pop(contract_id, None))}


def get_followup(contract_id: str) -> dict | None:
    return _FOLLOWUPS.get(contract_id)


def list_followups() -> list[dict]:
    """All open follow-ups, soonest due date first."""
    return sorted(_FOLLOWUPS.values(), key=lambda i: i.get("due_date") or "")


def _due(weeks: int) -> tuple[str, str]:
    dt = datetime.now(timezone.utc) + timedelta(weeks=weeks)
    return dt.date().isoformat(), dt.strftime("%d %b")


_SEED = [
    {
        "contract_id": "CTS-2023-0417",
        "contract_title": "Ms/Mr Santos · Avida Towers Verte 21-C",
        "weeks": 4,
        "reason": "Chase the BIR eCAR; once released, move the file to the Registry of Deeds.",
    },
    {
        "contract_id": "CTS-2021-0555",
        "contract_title": "Ms/Mr Delgado · Arbor Lanes Building 3",
        "weeks": 3,
        "reason": "Re-check the Registry of Deeds; nudge the buyer if the title has not been released.",
    },
]


def seed_followups(force: bool = False) -> None:
    """Pre-populate a couple of realistic follow-ups so the Alerts screen shows
    the section on a fresh server; live ones set during the walkthrough add on
    top. `force` wipes and re-seeds (used by the 'Reset demo' control)."""
    if force:
        _FOLLOWUPS.clear()
    if _FOLLOWUPS:
        return
    for s in _SEED:
        due_date, due_label = _due(s["weeks"])
        set_followup(
            s["contract_id"], s["contract_title"], due_date, due_label, s["reason"],
            created_by="Amicassa CSD",
        )
