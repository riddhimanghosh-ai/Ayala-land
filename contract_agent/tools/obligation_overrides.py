"""
Manual status overrides for tracked obligations.

Obligation status is computed from contract data (due-date math, keyword
flags on fields like `amortization_status`). That's a reasonable proxy today,
but the underlying data is synthetic narrative text, not a real payment
ledger — so the computed status can be wrong or stale for a given file. This
lets a user correct it by hand (e.g. "payment actually posted, mark met")
without needing the upstream system of record to be wired up first.

An override is keyed by (contract_id, basis) — `basis` (e.g. "Art. 3 — Title
Transfer") is stable per obligation within a contract, since each contract
type generates a fixed, distinct set of obligations in `obligations.py`.

Storage is in-memory and resets when the server restarts — same tradeoff as
the review queue.
"""

from datetime import datetime, timezone

STATUS_OPTIONS = ["overdue", "due-soon", "pending", "upcoming", "met"]

_OVERRIDES: dict[str, dict] = {}


def _key(contract_id: str, basis: str) -> str:
    return f"{contract_id}::{basis}"


def set_override(contract_id: str, basis: str, status: str, set_by: str = "Legal") -> dict:
    if status not in STATUS_OPTIONS:
        raise ValueError(f"Unknown status '{status}' — must be one of {STATUS_OPTIONS}")
    rec = {
        "contract_id": contract_id,
        "basis": basis,
        "status": status,
        "set_by": set_by,
        "set_at": datetime.now(timezone.utc).isoformat(),
    }
    _OVERRIDES[_key(contract_id, basis)] = rec
    return rec


def clear_override(contract_id: str, basis: str) -> dict:
    _OVERRIDES.pop(_key(contract_id, basis), None)
    return {"contract_id": contract_id, "basis": basis, "cleared": True}


def get_override(contract_id: str, basis: str) -> dict | None:
    return _OVERRIDES.get(_key(contract_id, basis))
