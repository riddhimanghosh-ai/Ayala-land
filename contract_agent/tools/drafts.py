"""
Deterministic draft-communication composer for the Alerts screen.

Every alert carries a pre-composed, properly formatted draft email — recipient,
Cc, subject, the source documents it is grounded in, and a full letter body —
so the console can show a realistic, routable draft instantly, without waiting
on a live model call. This is the same shape of output the live Q&A agent
produces generatively; here it is authored deterministically from the contract
record so the demo's routing flow is reliable and reproducible.

The draft dict shape:
    {
        "to": "notices@rustan.com.ph",
        "cc": "legal@ayalaland.com.ph; leasing@ayalamalls.com.ph",
        "subject": "Notice of Renewal — Ayala Center Cebu (ALM-2024-0847)",
        "grounded_in": ["ALM-2024-0847 §12.3", "Ayala Malls anchor-lease playbook v4"],
        "body": "Dear ...,\n\n...\n\nVery truly yours,\n\n...",
    }
"""

import re

# Internal recipients copied on each draft, keyed by the routing team.
_TEAM_CC = {
    "legal": "legal@ayalaland.com.ph",
    "procurement": "procurement@ayalaland.com.ph",
    "commercial": "leasing@ayalamalls.com.ph",
}

# The person who signs the outgoing communication, per routing team.
_TEAM_SIGNATORY = {
    "legal": ("Ma. Cristina Reyes", "Head of Legal"),
    "procurement": ("Rafael M. Ocampo", "Head of Procurement"),
    "commercial": ("Anna Gonzalez", "Commercial Director — Ayala Malls"),
}

_COMPANY_MARKERS = {
    "inc", "corp", "corporation", "ltd", "limited", "company", "co",
    "contractors", "holdings", "berhad", "solutions", "systems", "services",
    "enterprises", "development", "builders", "construction", "group",
}


def _recipient(counterparty: str, role: str | None) -> tuple[str, str, str]:
    """Return (salutation, contact_line, email) for the counterparty."""
    tokens = re.findall(r"[A-Za-z][A-Za-z&]*", counterparty or "")
    is_company = any(t.lower().rstrip(".") in _COMPANY_MARKERS for t in tokens)

    if is_company or not tokens:
        slug = (tokens[0].lower() if tokens else "counterparty")
        email = f"notices@{slug}.com.ph"
        return ("Sir/Madam", f"Authorized Representative, {counterparty}", email)

    # Individual (e.g. a buyer or named signatory).
    first, last = tokens[0], tokens[-1]
    email = f"{first.lower()}.{last.lower()}@email.com"
    honorific = "Mr./Ms."
    return (f"{honorific} {last}", counterparty, email)


def _signoff(team: str, entity: str) -> str:
    name, title = _TEAM_SIGNATORY.get(team, ("Contract & Legal Office", entity))
    return f"Very truly yours,\n\n{name}\n{title} — {entity}"


def _renewal_body(c: dict, salutation: str, team: str) -> str:
    entity = c.get("ayala_entity", "Ayala Land, Inc.")
    project = c.get("project") or c.get("title")
    eff = c.get("effective_date") or "the Effective Date"
    return (
        f"Dear {salutation},\n\n"
        f"Reference is made to the {c.get('type')} dated {eff} covering {project} "
        f'(the "Agreement"), between {entity} and {c.get("counterparty")}.\n\n'
        f"Pursuant to Clause 12.3 of the Agreement, this letter serves as {entity}'s formal "
        f"notice of intent to renew the Agreement for an additional five (5) year term, on the "
        f"following key commercial terms:\n\n"
        f"1. Base rent to be escalated by six percent (6.0%) over the current in-place rate, "
        f"consistent with the CPI-linked adjustment methodology in Annex B.\n"
        f"2. Common area maintenance (CAM) charges to be re-based to actuals for the prior "
        f"calendar year.\n"
        f"3. All other terms and conditions to remain in full force and effect.\n\n"
        f"Kindly acknowledge receipt of this notice at your earliest convenience. We would welcome "
        f"the opportunity to walk through these terms with you in person before the notice window "
        f"closes.\n\n"
        f"{_signoff(team, entity)}"
    )


def _sla_body(c: dict, salutation: str, team: str, sla_status: str) -> str:
    entity = c.get("ayala_entity", "Ayala Land, Inc.")
    return (
        f"Dear {salutation},\n\n"
        f'Reference is made to the {c.get("type")} covering {c.get("project") or c.get("title")} '
        f'(the "Agreement"), reference {c.get("id")}.\n\n'
        f"This notice is to formally advise that the service levels committed under the Agreement "
        f"have not been met for the current period. Our monitoring records the following status: "
        f"{sla_status or 'service levels non-compliant'}.\n\n"
        f"In accordance with the Agreement, {entity} is invoking the service-credit provision and "
        f"requests a written corrective-action plan within ten (10) Business Days of this notice, "
        f"setting out (i) the root cause of the shortfall, (ii) the remediation steps to be taken, "
        f"and (iii) a committed timeline for return to compliant service levels.\n\n"
        f"This notice is issued without prejudice to any other right or remedy available to "
        f"{entity} under the Agreement.\n\n"
        f"{_signoff(team, entity)}"
    )


def _expiry_body(c: dict, salutation: str, team: str, expired: bool) -> str:
    entity = c.get("ayala_entity", "Ayala Land, Inc.")
    lead = (
        "has expired" if expired
        else f"is approaching its expiry date of {c.get('expiry_date') or 'the stated term'}"
    )
    return (
        f"Dear {salutation},\n\n"
        f'Reference is made to the {c.get("type")} covering {c.get("project") or c.get("title")} '
        f'(the "Agreement"), reference {c.get("id")}, which {lead}.\n\n'
        f"To ensure continuity of the arrangement, {entity} would like to confirm your intent "
        f"regarding renewal. Kindly advise within five (5) Business Days whether you intend to "
        f"proceed on the current terms so that we may either prepare the renewal documentation or "
        f"begin an orderly transition.\n\n"
        f"Should operations be continuing on a holdover basis in the interim, this letter shall not "
        f"be construed as a waiver of any term of the Agreement.\n\n"
        f"{_signoff(team, entity)}"
    )


def compose_draft(c: dict, alert_type: str, meta: dict, team: str) -> dict:
    """Compose a full draft communication for one alert.

    Args:
        c: the contract record (from get_contract).
        alert_type: "notice_deadline" | "sla_breach" | "expiring".
        meta: the underlying alert dict (for status/sla_status fields).
        team: routing team key ("legal" | "procurement" | "commercial").
    """
    salutation, _contact, to_email = _recipient(
        c.get("counterparty", ""), c.get("counterparty_role")
    )
    cid = c.get("id", "")
    entity_cc = _TEAM_CC.get(team, "contracts@ayalaland.com.ph")

    if alert_type == "obligation":
        ob = meta.get("obligation", {})
        subject = f"Action required — {c.get('project') or c.get('title')} ({cid})"
        grounded = [f"{cid} — {ob.get('basis', 'obligation')}"]
        body = (
            f"Dear {salutation},\n\n"
            f'This concerns the {c.get("type")} covering {c.get("project") or c.get("title")} '
            f'(reference {cid}).\n\n'
            f"An obligation under this Agreement is now {('overdue' if ob.get('status') == 'overdue' else 'due shortly')}: "
            f"\"{ob.get('text', '')}\" (responsible party: {ob.get('owner', '—')}"
            f"{', due ' + ob['due'] if ob.get('due') else ''}).\n\n"
            f"Please confirm the current status and the steps being taken to bring this obligation into "
            f"compliance. If it has already been satisfied, kindly provide supporting documentation for "
            f"our records.\n\n"
            f"{_signoff(team, c.get('ayala_entity', 'Ayala Land, Inc.'))}"
        )
    elif alert_type == "sla_breach":
        subject = f"Service Level Notice — {c.get('project') or c.get('title')} ({cid})"
        grounded = [f"{cid} §7 (Service Levels)", f"{cid} §2 (Key Commercial Terms)"]
        body = _sla_body(c, salutation, team, meta.get("sla_status", ""))
    elif alert_type == "expiring":
        expired = meta.get("status") == "EXPIRED"
        subject = f"Contract Expiry & Renewal Intent — {cid}"
        grounded = [f"{cid} §2 (Term)", f"{cid} §12 (Renewal)"]
        body = _expiry_body(c, salutation, team, expired)
    else:  # notice_deadline / renewal
        subject = f"Notice of Renewal — {c.get('project') or c.get('title')} ({cid})"
        grounded = [f"{cid} §12.3", "Ayala Malls anchor-lease playbook v4"]
        body = _renewal_body(c, salutation, team)

    return {
        "to": to_email,
        "cc": entity_cc,
        "subject": subject,
        "grounded_in": grounded,
        "body": body,
    }


def draft_as_text(draft: dict) -> str:
    """Flatten a draft dict into the markdown-ish string the review queue and
    review screen render (labels get bolded, citations get chipped)."""
    return (
        f"**To:** {draft['to']}\n"
        f"**Cc:** {draft['cc']}\n"
        f"**Subject:** {draft['subject']}\n"
        f"**Grounded in:** {', '.join(draft['grounded_in'])}\n\n"
        f"{draft['body']}"
    )
