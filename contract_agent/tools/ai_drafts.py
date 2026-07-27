"""
Real-time, model-generated draft communications for the Alerts screen.

Calls Gemini directly — not through the ADK Router/Agent Engine, since this
is a single well-specified generation task (compose one email), not a
multi-agent conversation — to compose a properly formatted business letter
grounded in the alert's contract and clause context, live, at the moment a
user clicks "Draft response."

Falls back to the deterministic composer in tools/drafts.py if the model
call fails for any reason (credentials not configured/granted, network
error, malformed output) so the Alerts screen never breaks even where
Vertex AI access isn't set up yet (e.g. the Vercel service account before
its IAM grant) — see get_ai_or_fallback_draft().
"""

import json

from contract_agent import config
from contract_agent.gcp_auth import get_credentials
from contract_agent.tools.drafts import _TEAM_CC, _TEAM_SIGNATORY, compose_draft

_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "to": {"type": "string", "description": "Best-guess external recipient email for the counterparty"},
        "cc": {"type": "string", "description": "The internal team address to Cc"},
        "subject": {"type": "string"},
        "body": {"type": "string", "description": "The full letter body: salutation through sign-off"},
        "grounded_in": {
            "type": "array", "items": {"type": "string"},
            "description": "Short clause/document references this draft relies on, e.g. 'CID §12.3'",
        },
    },
    "required": ["to", "cc", "subject", "body", "grounded_in"],
}

_SYSTEM_INSTRUCTION = (
    "You are the drafting module of Ayala Land's Contract & Legal Agent. Given a "
    "contract record and a specific alert (a renewal deadline, an SLA breach, an "
    "expiring contract, or an overdue obligation), draft a single professional "
    "business-letter email addressed to the counterparty. Ground every factual "
    "claim in the contract fields provided — never invent dates, amounts, or "
    "clause numbers that aren't in the input. Sign off with the exact name and "
    "title given for the routing team. Match the formal, precise tone of "
    "Philippine real-estate/legal correspondence. Return ONLY the requested "
    "JSON fields — no commentary outside the schema."
)

_client = None


def _get_client():
    global _client
    if _client is None:
        from google import genai

        _client = genai.Client(
            vertexai=True,
            project=config.GOOGLE_CLOUD_PROJECT,
            location=config.GOOGLE_CLOUD_LOCATION,
            credentials=get_credentials(),
        )
    return _client


def _build_prompt(c: dict, alert_type: str, meta: dict, team: str) -> str:
    cid = c.get("id", "")
    team_cc = _TEAM_CC.get(team, "contracts@ayalaland.com.ph")
    signatory_name, signatory_title = _TEAM_SIGNATORY.get(
        team, ("Contract & Legal Office", c.get("ayala_entity", "Ayala Land, Inc."))
    )
    lines = [
        f"Contract ID: {cid}",
        f"Contract type: {c.get('type')}",
        f"Project/title: {c.get('project') or c.get('title')}",
        f"Ayala entity: {c.get('ayala_entity', 'Ayala Land, Inc.')}",
        f"Counterparty: {c.get('counterparty')}",
        f"Effective date: {c.get('effective_date')}",
        f"Expiry date: {c.get('expiry_date')}",
        f"Alert type: {alert_type}",
        f"Alert details (JSON): {json.dumps(meta, default=str)}",
        f"Routing team: {team} (internal Cc address: {team_cc})",
        f"Sign off as: {signatory_name}, {signatory_title}",
    ]
    return (
        "Draft the communication for this alert.\n\n" + "\n".join(lines) +
        "\n\nReturn JSON with: to, cc (use the internal Cc address given above), "
        "subject, body (full letter — salutation, one or more clear paragraphs, "
        "sign-off with the given name and title, no markdown formatting), and "
        "grounded_in."
    )


def generate_ai_draft(c: dict, alert_type: str, meta: dict, team: str) -> dict:
    """Generate a draft via Gemini, in the same {to, cc, subject, body,
    grounded_in} shape as tools/drafts.compose_draft(). Raises on any
    failure — callers should catch and fall back to compose_draft()."""
    from google.genai import types

    client = _get_client()
    resp = client.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=_build_prompt(c, alert_type, meta, team),
        config=types.GenerateContentConfig(
            system_instruction=_SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=_RESPONSE_SCHEMA,
            temperature=0.4,
        ),
    )
    data = json.loads(resp.text)
    for key in ("to", "cc", "subject", "body", "grounded_in"):
        if key not in data:
            raise ValueError(f"AI draft missing required field '{key}'")
    return data


def get_ai_or_fallback_draft(c: dict, alert_type: str, meta: dict, team: str) -> dict:
    """Try the live model first; fall back to the deterministic composer on
    any failure. Result is tagged with `generated_by` so the UI can show
    which path actually produced it."""
    try:
        draft = generate_ai_draft(c, alert_type, meta, team)
        draft["generated_by"] = "ai"
        return draft
    except Exception as e:
        draft = compose_draft(c, alert_type, meta, team)
        draft["generated_by"] = "fallback"
        draft["fallback_reason"] = str(e)
        return draft


_REFINE_SYSTEM_INSTRUCTION = (
    "You are the drafting module of Ayala Land's Contract & Legal Agent, now "
    "REVISING an already-drafted business email per specific feedback from "
    "the reviewer (e.g. 'make it shorter', 'soften the tone', 'mention the "
    "grace period'). Apply exactly the requested change while preserving "
    "every other fact — dates, amounts, clause references, recipient — "
    "unless the instruction itself asks to change them. Never invent new "
    "facts. Return the FULL revised draft (all fields, not just the changed "
    "part). Return ONLY the requested JSON fields — no commentary."
)


def _build_refine_prompt(current: dict, instruction: str, contract: dict | None) -> str:
    lines = [
        f"Current To: {current.get('to', '')}",
        f"Current Cc: {current.get('cc', '')}",
        f"Current Subject: {current.get('subject', '')}",
        "Current Body:",
        current.get("body", ""),
    ]
    if contract:
        ctx = {k: contract.get(k) for k in
               ("id", "type", "project", "title", "counterparty", "effective_date", "expiry_date")}
        lines.append(f"\nContract context (for grounding — do not invent facts beyond this): {json.dumps(ctx, default=str)}")
    lines.append(f"\nRequested change: {instruction}")
    return (
        "Revise the draft below per the requested change. Return the full "
        "revised draft, not just the changed portion.\n\n" + "\n".join(lines)
    )


def refine_draft(current: dict, instruction: str, contract: dict | None = None) -> dict:
    """Revise an existing draft per a free-text instruction. Unlike initial
    generation, there's no deterministic fallback for an arbitrary
    instruction — this raises on failure, and callers should leave the
    existing draft untouched rather than losing it."""
    from google.genai import types

    client = _get_client()
    resp = client.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=_build_refine_prompt(current, instruction, contract),
        config=types.GenerateContentConfig(
            system_instruction=_REFINE_SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=_RESPONSE_SCHEMA,
            temperature=0.4,
        ),
    )
    data = json.loads(resp.text)
    for key in ("to", "cc", "subject", "body", "grounded_in"):
        if key not in data:
            raise ValueError(f"Refined draft missing required field '{key}'")
    return data
