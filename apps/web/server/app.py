"""
FastAPI server that fronts the Ayala Land Contract & Legal Agent for the 3
persona UIs. Deployable to Vercel (or any Python host) — this app is
deliberately ADK-free.

The Router + 5 sub-agents already run as a managed Vertex AI Agent Engine
deployment (see apps/agent/scripts/deploy_agent_engine.py). Rather than
re-running the ADK Runner in-process — which would require bundling the full
google-adk dependency tree into every serverless invocation — this server
calls that deployed agent REMOTELY for chat, and hits the pure-Python tools
directly (no LLM, no ADK) for the Portfolio/Alerts/Ingestion data screens.

Run locally:  ./.venv/bin/uvicorn apps.web.server.app:app --reload --port 8000
Then open:    http://localhost:8000/legal  /csd  /buyer
"""

import json
import re
import sys
import uuid
from functools import lru_cache
from pathlib import Path

# Make the repo-root `contract_agent` package importable regardless of where
# this process is launched from (local dev, Vercel, etc). Only its `tools`
# and `config` submodules are used here — never `contract_agent.agent`, so
# google-adk is never imported by this app.
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from contract_agent import config
from contract_agent.tools.ai_drafts import get_ai_or_fallback_draft, refine_draft
from contract_agent.tools.alert_feed import get_alert_feed
from contract_agent.tools.clauses import assess_risk, get_clauses
from contract_agent.tools.contract_store import all_contracts, get_contract
from contract_agent.tools.docai import parse_with_document_ai
from contract_agent.tools.extraction import extract_contract
from contract_agent.tools.obligations import get_obligations
from contract_agent.tools.playbook import playbook_review
from contract_agent.tools.portfolio import TEAMS, portfolio_stats
from contract_agent.tools.mailer import MailerNotConfigured, is_configured as is_mailer_configured, send_email
from contract_agent.tools.review_queue import (
    all_approved, approve_item, get_item, list_queue, mark_sent, resolve_item,
    seed_demo_queue, submit_for_review, update_fields,
)
from contract_agent.tools.titles import (
    all_buyer_contracts, buyer_documents, buyer_full_detail, buyer_paper_context,
    compose_document_request, compose_payment_nudge,
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontends"

app = FastAPI(title="Ayala Land Contract & Legal Agent")
seed_demo_queue()

# Persona framing prepended to the user's message. This is how the same agent
# graph serves three different consoles with appropriately scoped behavior.
PERSONA_CONTEXT = {
    "legal": (
        "[Console: Legal team. Full access to all contracts. The user is a "
        "lawyer reviewing clauses, risk, obligations, and renewals.]"
    ),
    "csd": (
        "[Console: Amicassa Customer Service (CSD). The user is a support agent "
        "assisting buyers with title-transfer, turnover, and payment status. "
        "Look buyers up by name or contract number.]"
    ),
    "buyer": (
        "[Console: Buyer self-service portal. The user is the buyer on contract "
        "{contract_id}. ONLY discuss that contract; do not reveal others. Answer "
        "warmly and simply about their title, turnover, and payment status.]"
    ),
}


class ChatRequest(BaseModel):
    persona: str = "legal"
    session_id: str | None = None
    message: str
    contract_id: str | None = None  # for the buyer portal


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    trace: list[dict]
    agents_used: list[str]


# ---- Remote Agent Engine client (lazy singleton) ----

_agent_engine = None


def _get_agent_engine():
    """Connect to the already-deployed Agent Engine resource, once per process."""
    global _agent_engine
    if _agent_engine is None:
        if not config.AGENT_ENGINE_RESOURCE_NAME:
            raise RuntimeError(
                "AGENT_ENGINE_RESOURCE_NAME is not set. Deploy the agent first "
                "with apps/agent/scripts/deploy_agent_engine.py, then set that "
                "resource name in .env / your host's environment variables."
            )
        import vertexai
        from vertexai import agent_engines

        from contract_agent.gcp_auth import get_credentials

        vertexai.init(
            project=config.GOOGLE_CLOUD_PROJECT,
            location=config.GOOGLE_CLOUD_LOCATION,
            credentials=get_credentials(),
        )
        _agent_engine = agent_engines.get(config.AGENT_ENGINE_RESOURCE_NAME)
    return _agent_engine


def _run_chat_sync(user_id: str, session_id: str | None, text: str) -> ChatResponse:
    """Blocking call to the remote agent — run off the event loop via threadpool."""
    engine = _get_agent_engine()

    if session_id:
        remote_session_id = session_id
    else:
        remote_session_id = engine.create_session(user_id=user_id)["id"]

    answer_parts: list[str] = []
    trace: list[dict] = []
    agents_used: list[str] = []

    for event in engine.stream_query(user_id=user_id, session_id=remote_session_id, message=text):
        author = event.get("author")
        if author and author not in agents_used and author != "user":
            agents_used.append(author)

        for part in event.get("content", {}).get("parts", []):
            if "function_call" in part:
                fc = part["function_call"]
                trace.append({
                    "type": "tool_call", "agent": author,
                    "tool": fc.get("name"), "args": fc.get("args") or {},
                })
            elif "function_response" in part:
                fr = part["function_response"]
                trace.append({
                    "type": "tool_result", "agent": author, "tool": fr.get("name"),
                    # Captured so the buyer-scope guard can inspect what the
                    # remote agent actually retrieved. Stripped before the
                    # response is returned to an external (buyer) client.
                    "data": fr.get("response"),
                })
            elif part.get("text"):
                answer_parts.append(part["text"])

    return ChatResponse(
        session_id=remote_session_id,
        answer="".join(answer_parts).strip() or "(no response)",
        trace=trace,
        agents_used=agents_used,
    )


# ---- Buyer scope guard (hard, data-layer enforcement) --------------------
#
# The buyer portal is an EXTERNAL surface: a buyer must never receive any data
# about another buyer's contract. The persona prompt asks the model to stay in
# scope, but a prompt is not a security boundary. Because the agent runs on a
# remote Agent Engine we cannot block a tool call mid-flight — but this server
# sees the full trace (tool-call args + retrieved data) and the final answer
# before returning them. So we enforce scope at the API boundary: if the
# response references ANY contract other than the buyer's own, we refuse.

_CONTRACT_ID_RE = re.compile(r"\b[A-Z]{3}-\d{4}-\d{4}\b")


@lru_cache(maxsize=1)
def _buyer_identities() -> dict[str, str]:
    """Map every contract id -> counterparty (buyer) name, for leak detection."""
    return {c["id"].upper(): (c.get("counterparty") or "") for c in all_contracts()}


def _scan_blob(resp: "ChatResponse") -> str:
    """Everything the buyer could observe or that fed the answer, as one string."""
    parts = [resp.answer or ""]
    for t in resp.trace:
        if t.get("type") == "tool_call":
            parts.append(json.dumps(t.get("args") or {}, default=str))
        elif t.get("type") == "tool_result":
            parts.append(json.dumps(t.get("data") or "", default=str))
    return "\n".join(parts)


def _buyer_scope_violation(authorized_id: str | None, resp: "ChatResponse") -> bool:
    """True if the response touches or names any contract other than `authorized_id`."""
    authorized_id = (authorized_id or "").strip().upper()
    if not authorized_id:
        return True  # buyer chat with no contract in scope — refuse outright
    blob = _scan_blob(resp)

    # 1) Any contract id other than the buyer's own.
    if set(_CONTRACT_ID_RE.findall(blob.upper())) - {authorized_id}:
        return True

    # 2) Any other buyer's full name surfacing in what the buyer would see.
    low = blob.lower()
    for cid, name in _buyer_identities().items():
        if cid == authorized_id or not name:
            continue
        if name.lower() in low:
            return True
    return False


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    framing = PERSONA_CONTEXT.get(req.persona, "")
    if req.persona == "buyer":
        # Isolate the remote session per contract so a buyer can never resume
        # or inherit another buyer's conversation context.
        user_id = f"buyer_{(req.contract_id or 'unknown').strip().lower()}"
        framing = framing.format(contract_id=req.contract_id or "UNKNOWN")
    else:
        user_id = f"{req.persona}_user"
    text = f"{framing}\n\n{req.message}" if framing else req.message

    try:
        resp = await run_in_threadpool(_run_chat_sync, user_id, req.session_id, text)
    except Exception as e:
        return ChatResponse(
            session_id=req.session_id or f"s_{uuid.uuid4().hex[:12]}",
            answer=f"⚠️ Could not reach the agent: {e}",
            trace=[], agents_used=[],
        )

    # Hard scope enforcement for the external buyer surface.
    if req.persona == "buyer":
        if _buyer_scope_violation(req.contract_id, resp):
            return ChatResponse(
                session_id=resp.session_id,
                answer=(
                    f"I can only help with your own contract ({req.contract_id}). "
                    "I'm not able to share any information about another buyer or property."
                ),
                trace=[], agents_used=resp.agents_used,
            )
        # Never expose the internal tool trace to an external buyer, even when clean.
        resp.trace = []

    return resp


# ---- Console data endpoints (real contract data, no LLM required) ----

@app.get("/api/portfolio")
def api_portfolio():
    return portfolio_stats()


@app.get("/api/alerts")
def api_alerts():
    return {"as_of": config.DEMO_TODAY, "alerts": get_alert_feed()}


@app.post("/api/alerts/{alert_id}/draft")
def api_alert_draft(alert_id: str):
    """Generate a draft communication for this alert live, via Gemini —
    called when a user clicks "Draft response" rather than precomputed, so
    the demo shows real-time generation. Falls back to the deterministic
    composer (tools/drafts.py) if the model call fails for any reason."""
    alert = next((a for a in get_alert_feed() if a["id"] == alert_id), None)
    if not alert:
        return {"error": f"No alert found with id '{alert_id}'."}
    c = get_contract(alert_id)
    if not c:
        return {"error": f"No contract found with id '{alert_id}'."}
    return get_ai_or_fallback_draft(c, alert["alert_type"], alert["meta"], alert["team"])


class DraftRefineRequest(BaseModel):
    to: str = ""
    cc: str = ""
    subject: str = ""
    body: str = ""
    grounded_in: list[str] = []
    instruction: str


@app.post("/api/alerts/{alert_id}/refine-draft")
def api_alert_refine_draft(alert_id: str, req: DraftRefineRequest):
    """Revise the currently-shown draft per free-text feedback (e.g. "make
    it shorter"). No deterministic fallback exists for an arbitrary
    instruction — on failure, return a clear error so the caller keeps
    showing the pre-refine draft rather than losing it."""
    c = get_contract(alert_id)
    if not c:
        return {"error": f"No contract found with id '{alert_id}'."}
    current = {"to": req.to, "cc": req.cc, "subject": req.subject, "body": req.body, "grounded_in": req.grounded_in}
    try:
        revised = refine_draft(current, req.instruction, c)
    except Exception as e:
        return {"error": f"Could not refine draft: {e}"}
    revised["generated_by"] = "ai"
    return revised


@app.get("/api/obligations")
def api_obligations():
    """Portfolio-wide roll-up of every tracked obligation and playbook deviation
    across all contracts — the 'what's slipping anywhere' command-center view."""
    from collections import Counter

    from contract_agent.tools.contract_store import all_contracts

    obligations: list[dict] = []
    deviations: list[dict] = []
    for c in all_contracts():
        cid = c["id"]
        for o in get_obligations(cid).get("obligations", []):
            obligations.append({**o, "contract_id": cid, "contract_title": c["title"],
                                "contract_type": c["type"]})
        for chk in playbook_review(cid).get("checks", []):
            if chk["verdict"] == "deviation":
                deviations.append({**chk, "contract_id": cid, "contract_title": c["title"]})

    order = {"overdue": 0, "due-soon": 1, "pending": 2, "upcoming": 3, "met": 4}
    obligations.sort(key=lambda o: order.get(o["status"], 5))
    deviations.sort(key=lambda d: 0 if d.get("severity") == "high" else 1)
    return {
        "obligations": obligations,
        "deviations": deviations,
        "counts": dict(Counter(o["status"] for o in obligations)),
    }


@app.post("/api/obligations/{contract_id}/payment-nudge")
def api_payment_nudge(contract_id: str):
    """Proactively remind a buyer whose amortization is due-soon or overdue,
    routed through the Review Queue like every other buyer-facing message —
    the point is to catch it before it becomes an overdue obligation someone
    has to chase after the fact."""
    draft = compose_payment_nudge(contract_id)
    if "error" in draft:
        return draft
    c = get_contract(contract_id)
    return submit_for_review(
        contract_id, f"Payment nudge · {c.get('unit') or contract_id}", "legal",
        draft["to"], draft["cc"], draft["subject"], draft["body"],
        requested_by="Amicassa / Post-Sales",
    )


@lru_cache(maxsize=64)
def _pdf_page_count(contract_id: str) -> int:
    """Total pages in a contract's source PDF — powers the viewer's page nav.
    Cached per id since the PDFs are static demo artifacts."""
    path = config.CONTRACTS_PDF_DIR / f"{contract_id}.pdf"
    if not path.exists():
        return 0
    try:
        from pypdf import PdfReader

        return len(PdfReader(str(path)).pages)
    except Exception:
        return 0


@app.get("/api/ingestion/{contract_id}")
def api_ingestion(contract_id: str, live_docai: bool = False):
    c = get_contract(contract_id)
    if not c:
        return {"error": f"No contract found with id '{contract_id}'."}
    extracted = extract_contract(contract_id)
    clauses = get_clauses(contract_id)
    risk = assess_risk(contract_id)
    docai = parse_with_document_ai(contract_id) if live_docai else None
    return {
        "id": c["id"],
        "title": c["title"],
        "clauses": clauses.get("clauses", []),
        "extracted": extracted,
        "risk": risk.get("risks", []),
        "obligations": get_obligations(contract_id),
        "playbook": playbook_review(contract_id),
        "page_count": _pdf_page_count(contract_id),
        "docai": docai,
    }


@app.get("/api/documents/{contract_id}")
def api_document(contract_id: str):
    path = config.CONTRACTS_PDF_DIR / f"{contract_id}.pdf"
    if not path.exists():
        return {"error": f"No document found for '{contract_id}'."}
    # Explicit `inline` disposition — FileResponse's `filename=` kwarg defaults
    # to `attachment`, which forces a download instead of rendering in the
    # <iframe> viewer.
    return FileResponse(
        path, media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{contract_id}.pdf"'},
    )


@app.get("/api/meta")
def api_meta():
    return {
        "model": config.GEMINI_MODEL,
        "available_models": config.AVAILABLE_MODELS,
        "project": config.GOOGLE_CLOUD_PROJECT,
        "location": config.GOOGLE_CLOUD_LOCATION,
        "demo_today": config.DEMO_TODAY,
        "docai_configured": bool(config.DOCAI_PROCESSOR_ID),
        "vertex_search_configured": bool(config.VERTEX_SEARCH_ENGINE_ID),
        "agent_engine_configured": bool(config.AGENT_ENGINE_RESOURCE_NAME),
    }


class ModelSelectRequest(BaseModel):
    model: str


@app.post("/api/model")
def api_model_set(req: ModelSelectRequest):
    """Switch the model used for direct, single-shot Gemini calls (Alerts
    drafts/refine). Does not affect the chat/Q&A agents — those run on an
    already-deployed Vertex AI Agent Engine with a model baked in at deploy
    time."""
    if req.model not in config.AVAILABLE_MODELS:
        return {"error": f"Unknown model '{req.model}'."}
    config.GEMINI_MODEL = req.model
    return {"model": config.GEMINI_MODEL}


@app.get("/api/csd/buyers")
def api_csd_buyers():
    return all_buyer_contracts()


@app.get("/api/buyer/{contract_id}")
def api_buyer_detail(contract_id: str):
    return buyer_full_detail(contract_id)


@app.get("/api/buyer/{contract_id}/docs")
def api_buyer_docs(contract_id: str):
    return buyer_documents(contract_id)


class DocumentRequestRequest(BaseModel):
    doc_type: str
    note: str = ""


@app.post("/api/buyer/{contract_id}/request-document")
def api_buyer_request_document(contract_id: str, req: DocumentRequestRequest):
    """Buyer self-service: request a document (SOA, title copy, etc.) from
    the portal. Composed as an internal task and routed straight into the
    Review Queue for Legal to forward to the Amicassa CSD desk — same
    human-in-the-loop guarantee as every other outbound communication."""
    draft = compose_document_request(contract_id, req.doc_type, req.note)
    if "error" in draft:
        return draft
    c = get_contract(contract_id)
    return submit_for_review(
        contract_id, f"Document request · {c.get('unit') or contract_id}", "legal",
        draft["to"], draft["cc"], draft["subject"], draft["body"],
        requested_by="Buyer Portal",
    )


def _paper_page(title: str, seal: str, meta: list[tuple[str, str]], body_html: str,
                footer: str) -> str:
    rows = "".join(
        f'<tr><td class="k">{k}</td><td class="v">{v}</td></tr>' for k, v in meta
    )
    return f"""<!doctype html><html><head><meta charset="utf-8"/>
<title>{title}</title>
<style>
  body {{ font-family: 'Source Serif 4', Georgia, serif; color:#111; background:#f3f4f6; margin:0; padding:40px 16px; }}
  .doc {{ max-width:720px; margin:0 auto; background:#fff; border:1px solid #d8dbe0; box-shadow:0 2px 14px rgba(16,24,40,.08); padding:52px 56px; }}
  .seal {{ font-family:'JetBrains Mono',monospace; font-size:11px; letter-spacing:.18em; text-transform:uppercase; color:#15803D; }}
  h1 {{ font-size:22px; margin:6px 0 2px; letter-spacing:-.01em; }}
  .sub {{ color:#5C6066; font-size:13px; margin:0 0 26px; }}
  table {{ width:100%; border-collapse:collapse; margin:18px 0 22px; }}
  td {{ padding:9px 0; border-bottom:1px solid #eef0f2; font-size:14px; vertical-align:top; }}
  td.k {{ font-family:'JetBrains Mono',monospace; font-size:10.5px; letter-spacing:.08em; text-transform:uppercase; color:#5C6066; width:210px; }}
  td.v {{ color:#111; }}
  .body {{ font-size:14px; line-height:1.6; color:#1A1A1A; }}
  .foot {{ margin-top:34px; padding-top:16px; border-top:1px solid #eef0f2; font-size:11.5px; color:#8A8F96; line-height:1.5; }}
  .stamp {{ display:inline-block; margin-top:18px; border:1.5px solid #15803D; color:#15803D; border-radius:6px; padding:7px 12px; font-family:'JetBrains Mono',monospace; font-size:11px; letter-spacing:.1em; text-transform:uppercase; }}
</style></head><body><div class="doc">
  <div class="seal">{seal}</div>
  <h1>{title}</h1>
  <p class="sub">Republic of the Philippines</p>
  <table>{rows}</table>
  <div class="body">{body_html}</div>
  <div class="foot">{footer}</div>
</div></body></html>"""


@app.get("/api/buyer/{contract_id}/paper/{kind}")
def api_buyer_paper(contract_id: str, kind: str):
    """Render a synthetic, view-only title document (eCAR / Registry receipt /
    title) for a buyer's contract. These are demo artifacts generated from the
    contract's data — there is no real PDF on file for them."""
    ctx = buyer_paper_context(contract_id)
    if not ctx:
        return HTMLResponse("<h1>Document not found</h1>", status_code=404)
    unit = ctx["unit"] or "—"
    project = ctx["project"] or "—"
    buyer = ctx["buyer"]
    refs = ctx["refs"]
    disclaimer = ("Synthetic demo document — generated from contract data for "
                  "demonstration only. Not a genuine government record.")

    if kind == "ecar":
        html = _paper_page(
            "Certificate Authorizing Registration",
            "Bureau of Internal Revenue · eCAR",
            [("eCAR / CAR No.", refs.get("ecar") or "—"),
             ("Taxpayer / Buyer", buyer),
             ("Property", f"{unit}, {project}"),
             ("Reference contract", ctx["contract_id"]),
             ("Taxes cleared", "Capital Gains Tax · Documentary Stamp Tax")],
            "<p>This certifies that the internal revenue taxes due on the transfer of "
            "the property described above have been <b>paid in full</b>, and that the "
            "transaction is <b>authorized for registration</b> with the Registry of Deeds.</p>"
            "<div class='stamp'>Taxes paid · authorized for registration</div>",
            disclaimer)
    elif kind == "rd":
        html = _paper_page(
            "Lodgement Receipt",
            "Registry of Deeds",
            [("Receipt No.", refs.get("rd") or "—"),
             ("Presented by", "Amicassa Docs & Titling"),
             ("Registered owner (buyer)", buyer),
             ("Property", f"{unit}, {project}"),
             ("Reference contract", ctx["contract_id"])],
            "<p>The documents for the transfer of the above property have been "
            "<b>received and lodged</b> for issuance of the new certificate of title. "
            "Processing is in progress; the owner's duplicate certificate will be "
            "released upon completion of annotation.</p>"
            "<div class='stamp'>Lodged · title in process</div>",
            disclaimer)
    elif kind == "tct":
        html = _paper_page(
            "Certificate of Title",
            "Registry of Deeds · TCT / CCT",
            [("Title No.", refs.get("tct") or "—"),
             ("Registered owner", buyer),
             ("Property", f"{unit}, {project}"),
             ("Reference contract", ctx["contract_id"])],
            "<p>This certifies that title to the property described above is registered "
            "in the name of the buyer named herein, free of the encumbrances discharged "
            "on transfer.</p>"
            "<div class='stamp'>Title issued</div>",
            disclaimer)
    else:
        return HTMLResponse("<h1>Unknown document</h1>", status_code=404)

    return HTMLResponse(html, headers=_NO_STORE)


# ---- Review / approval queue ----

class ReviewSubmitRequest(BaseModel):
    contract_id: str
    contract_title: str
    team: str
    to: str = ""
    cc: str = ""
    subject: str = ""
    body: str = ""
    requested_by: str = "Amicassa / Post-Sales"
    additional_approvers: list[str] = []


class ReviewActionRequest(BaseModel):
    action: str  # "request_edits" — "approve_send" now goes through /send


class ReviewEditRequest(BaseModel):
    to: str | None = None
    cc: str | None = None
    subject: str | None = None
    body: str | None = None


@app.post("/api/review/submit")
def api_review_submit(req: ReviewSubmitRequest):
    return submit_for_review(
        req.contract_id, req.contract_title, req.team,
        req.to, req.cc, req.subject, req.body, req.requested_by,
        req.additional_approvers,
    )


@app.get("/api/review/queue")
def api_review_queue(team: str | None = None):
    return {"teams": TEAMS, "items": list_queue(team), "gmail_configured": is_mailer_configured()}


@app.post("/api/review/{item_id}/action")
def api_review_action(item_id: str, req: ReviewActionRequest):
    return resolve_item(item_id, req.action)


@app.post("/api/review/{item_id}/edit")
def api_review_edit(item_id: str, req: ReviewEditRequest):
    return update_fields(item_id, to=req.to, cc=req.cc, subject=req.subject, body=req.body)


class ReviewRefineRequest(BaseModel):
    instruction: str


@app.post("/api/review/{item_id}/refine")
def api_review_refine(item_id: str, req: ReviewRefineRequest):
    """Revise a pending item's draft per free-text feedback, then save the
    result in place — same idea as the Alerts-tab refine, but operating on
    an already-submitted item. Only pending items are editable."""
    item = get_item(item_id)
    if not item:
        return {"error": f"No review item found with id '{item_id}'."}
    if item["status"] != "pending":
        return {"error": "Only pending items can be refined."}
    contract = get_contract(item["contract_id"])  # None for non-contract items (e.g. raw Q&A drafts) — fine, refine still works
    current = {"to": item["to"], "cc": item["cc"], "subject": item["subject"], "body": item["body"], "grounded_in": []}
    try:
        revised = refine_draft(current, req.instruction, contract)
    except Exception as e:
        return {"error": f"Could not refine draft: {e}"}
    return update_fields(item_id, to=revised.get("to"), cc=revised.get("cc"),
                          subject=revised.get("subject"), body=revised.get("body"))


class ReviewApproveRequest(BaseModel):
    team: str


@app.post("/api/review/{item_id}/approve")
def api_review_approve(item_id: str, req: ReviewApproveRequest):
    """Record one team's sign-off on a multi-approver item (e.g. a
    high-severity alert routed to both Legal and Commercial). Does not send
    anything — sending is still the separate /send step, and is blocked
    until every required team has approved."""
    return approve_item(item_id, req.team)


@app.post("/api/review/{item_id}/send")
def api_review_send(item_id: str):
    """Approve & send, for real — sends the item's current To/Cc/Subject/body
    via Gmail SMTP and only marks the item 'sent' if the send actually
    succeeds, so a failed send leaves it pending (and unedited) for retry."""
    item = get_item(item_id)
    if not item:
        return {"error": f"No review item found with id '{item_id}'."}
    if item["status"] != "pending":
        return {"error": "Only pending items can be sent."}
    if not all_approved(item):
        pending = [a["team_label"] for a in item["approvals"] if a["status"] != "approved"]
        return {"error": f"Still awaiting approval from: {', '.join(pending)}."}
    try:
        result = send_email(item["to"], item["cc"], item["subject"], item["body"])
    except MailerNotConfigured as e:
        return {"error": str(e)}
    except Exception as e:  # smtplib errors, bad recipients, network issues, etc.
        return {"error": f"Send failed: {e}"}
    updated = mark_sent(item_id, "gmail_smtp")
    return {**updated, "send_result": result}


@app.post("/api/demo/reset")
def api_demo_reset():
    """Restore the review queue to its pristine seeded state — used by the
    'Reset demo' control so each walkthrough starts fresh with the original
    pending items, without restarting the server."""
    seed_demo_queue(force=True)
    return {"ok": True, "items": len(list_queue())}


# ---- Serve the frontends ----
# The internal workspace merges the former Legal / CSD / Review consoles into
# one app (console.html). /legal, /csd, /review all resolve to it and deep-link
# to the right module via the URL hash. The Buyer portal stays a separate,
# scoped surface (external persona — must never see other buyers' data).
#
# HTML is served no-store so browsers (and the console's embedded buyer iframe)
# never render a stale copy after an edit/redeploy.
_NO_STORE = {"Cache-Control": "no-store, must-revalidate"}


def _html(name: str) -> FileResponse:
    return FileResponse(FRONTEND_DIR / name, headers=_NO_STORE)


@app.get("/")
def index():
    return _html("console.html")


@app.get("/legal")
def legal():
    return _html("console.html")


@app.get("/csd")
def csd():
    return _html("console.html")


@app.get("/review")
def review():
    return _html("console.html")


@app.get("/buyer")
def buyer():
    return _html("buyer.html")
