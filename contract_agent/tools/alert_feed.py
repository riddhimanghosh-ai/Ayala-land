"""
Unified alert feed for the console's Alerts screen — merges renewal-deadline,
expiry, and SLA-breach signals from tools/alerts.py into one card-ready list
with authored severity, exposure, and recommended-action text (the same
judgment the live renewal_agent gives when asked — see prompts.RENEWAL_INSTRUCTION
— encoded here as deterministic copy so the dashboard renders instantly; the
Chat tab is where the user gets the live, generative version of this).
"""

from contract_agent.tools.alerts import (
    check_renewal_deadlines, contracts_expiring_within, sla_breaches,
)
from contract_agent.tools.contract_store import all_contracts, get_contract
from contract_agent.tools.drafts import compose_draft
from contract_agent.tools.obligations import get_obligations
from contract_agent.tools.portfolio import (
    TEAMS, business_unit, format_php, owner_for, parse_value, team_for,
)


def _action_for(alert_type: str, c: dict, meta: dict) -> str:
    auto = meta.get("auto_renewing")
    if alert_type == "notice_deadline":
        if meta["status"] in ("MISSED",) and auto:
            return (f"The {meta['days_until_deadline']*-1}-day-late notice window means this contract has "
                    f"likely already auto-renewed. Legal should confirm the renewal took effect and decide "
                    f"whether to accept the new term or pursue early termination.")
        if meta["status"] == "PASSED":
            return ("The counterparty's option/notice window has lapsed. Confirm intent directly and "
                    "prepare for either a late renewal or wind-down of the relationship.")
        return ("Notice deadline approaching. Decide on renewal intent now so there is time to "
                "negotiate terms before the window closes.")
    if alert_type == "sla_breach":
        return (f"Service levels are non-compliant ({meta.get('sla_status', '')}). Procurement should "
                f"invoke the penalty clause where applicable and request a corrective-action plan.")
    if alert_type == "expiring":
        if meta.get("status") == "EXPIRED":
            return "This contract has already expired. Confirm whether operations are continuing on a holdover basis and formalize a new agreement or wind-down."
        return "Expiry is approaching. Confirm renewal intent and start any required documentation now."
    return "Review with the appropriate owner."


def get_alert_feed() -> list[dict]:
    feed: dict[str, dict] = {}

    for a in check_renewal_deadlines()["alerts"]:
        c = get_contract(a["id"])
        sev = "high" if a["urgency"] == "HIGH" else "med"
        feed[a["id"]] = {
            "id": a["id"], "sev": sev,
            "title": f"{a['title']} — renewal notice {a['status'].lower()}",
            "contract": f"{a['id']} · {c['counterparty']}",
            "days_label": f"{abs(a['days_until_deadline'])} days {'ago' if a['days_until_deadline'] < 0 else 'left'}",
            "breach": f"Notice deadline was {a['notice_deadline']}",
            "exposure": format_php(*parse_value(c.get("total_contract_price"))),
            "action": _action_for("notice_deadline", c, a),
            "owner": owner_for(c),
            "team": team_for(c),
            "team_label": TEAMS.get(team_for(c), team_for(c)),
            "effective_date": c.get("effective_date"),
            "expiry_date": c.get("expiry_date"),
            "contract_type": c.get("type"),
            "kind": "renewal",
            "kind_label": "Renewal notice",
            "source": "check_renewal_deadlines",
            "alert_type": "notice_deadline", "meta": a,
            "draft": compose_draft(c, "notice_deadline", a, team_for(c)),
        }

    for b in sla_breaches()["breaches"]:
        c = get_contract(b["id"])
        existing = feed.get(b["id"])
        entry = {
            "id": b["id"], "sev": "high",
            "title": f"{b['title']} — SLA breach",
            "contract": f"{b['id']} · {b['counterparty']}",
            "days_label": "ongoing",
            "breach": b["sla_status"],
            "exposure": format_php(*parse_value(c.get("total_contract_price"))),
            "action": _action_for("sla_breach", c, b),
            "owner": owner_for(c),
            "team": team_for(c),
            "team_label": TEAMS.get(team_for(c), team_for(c)),
            "effective_date": c.get("effective_date"),
            "expiry_date": c.get("expiry_date"),
            "contract_type": c.get("type"),
            "kind": "sla",
            "kind_label": "SLA breach",
            "source": "sla_breaches",
            "alert_type": "sla_breach", "meta": b,
            "draft": compose_draft(c, "sla_breach", b, team_for(c)),
        }
        if existing:
            existing["title"] += " + SLA breach"
            existing["breach"] += f" · {b['sla_status']}"
            # An SLA breach is the more actionable communication — prefer it.
            existing["draft"] = entry["draft"]
            existing["alert_type"] = entry["alert_type"]
            existing["meta"] = entry["meta"]
            existing["kind"] = "sla"
            existing["kind_label"] = "Renewal + SLA breach"
            existing["source"] = "check_renewal_deadlines + sla_breaches"
        else:
            feed[b["id"]] = entry

    for e in contracts_expiring_within(60)["results"]:
        if e["id"] in feed:
            continue
        c = get_contract(e["id"])
        feed[e["id"]] = {
            "id": e["id"], "sev": "med" if e["status"] == "EXPIRING" else "high",
            "title": f"{e['title']} — {e['status'].lower()}",
            "contract": f"{e['id']} · {e['counterparty']}",
            "days_label": f"{abs(e['days_until_expiry'])} days {'ago' if e['days_until_expiry'] < 0 else 'left'}",
            "breach": f"Expiry date {e['expiry_date']}",
            "exposure": format_php(*parse_value(c.get("total_contract_price"))),
            "action": _action_for("expiring", c, e),
            "owner": owner_for(c),
            "team": team_for(c),
            "team_label": TEAMS.get(team_for(c), team_for(c)),
            "effective_date": c.get("effective_date"),
            "expiry_date": c.get("expiry_date"),
            "contract_type": c.get("type"),
            "kind": "expiring",
            "kind_label": "Expiry",
            "source": "contracts_expiring_within",
            "alert_type": "expiring", "meta": e,
            "draft": compose_draft(c, "expiring", e, team_for(c)),
        }

    # ---- Obligation-derived alerts ----
    # Overdue / due-soon tracked obligations become routable alerts too, so the
    # "nothing slips" loop covers commitments (arrears, title-SLA, take-out docs)
    # that the date/SLA scans above don't catch. One alert per not-yet-alerted
    # contract, from its most urgent obligation, to avoid double-counting.
    for c in all_contracts():
        cid = c["id"]
        if cid in feed:
            continue
        obls = get_obligations(cid).get("obligations", [])
        flagged = [o for o in obls if o["status"] in ("overdue", "due-soon")]
        if not flagged:
            continue
        ob = flagged[0]  # already sorted overdue-first by get_obligations
        team = team_for(c)
        sev = "high" if ob["status"] == "overdue" else "med"
        feed[cid] = {
            "id": cid, "sev": sev,
            "title": f"{c['title']} — obligation {ob['status']}",
            "contract": f"{cid} · {c['counterparty']}",
            "days_label": f"due {ob['due']}" if ob.get("due") else ob["status"],
            "breach": ob["text"],
            "exposure": format_php(*parse_value(c.get("total_contract_price"))),
            "action": f"{ob['owner']} to act. {'Overdue — escalate now.' if sev == 'high' else 'Due within 45 days.'}",
            "owner": ob["owner"],
            "team": team,
            "team_label": TEAMS.get(team, team),
            "effective_date": c.get("effective_date"),
            "expiry_date": c.get("expiry_date"),
            "contract_type": c.get("type"),
            "kind": "obligation",
            "kind_label": "Obligation",
            "source": "obligation tracker",
            "alert_type": "obligation", "meta": {"obligation": ob},
            "draft": compose_draft(c, "obligation", {"obligation": ob}, team),
        }

    sev_rank = {"high": 0, "med": 1, "low": 2}
    return sorted(feed.values(), key=lambda a: sev_rank[a["sev"]])
