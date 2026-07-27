# Ayala Land Contract & Legal Agent — PRD / Solution Document

_Internal review document. Purpose: let someone who was not in the build sessions read this, understand what the product is and isn't, then manually test every user journey end-to-end **before this is shared outside devx labs / Ayala Land / Google.**_

**Status:** Working prototype / pitch demo. Not production software. Synthetic data throughout.
**Owner:** devx labs, for Ayala Land (Rosco Panada) + Google Gemini Enterprise pitch.
**Companion docs:** `STORYLINE.md` (pitch narrative), `DEMO_SCRIPT.md` (30-min live-demo talk track). This document is different in purpose — it's for **verification**, not presentation.

---

## 1. What this is

A "Contract & Legal Agent" built on Google's Gemini Enterprise stack (ADK + Vertex AI Agent Engine, Document AI, Vertex AI Search, direct Gemini calls) that gives three audiences one grounded source of truth over Ayala Land's contract portfolio:

- **Legal / Procurement / Commercial staff** — a command center: portfolio visibility, live document extraction, proactive alerts with AI-drafted responses, obligation tracking, playbook-deviation flags, natural-language Q&A, and a real approval-and-send workflow.
- **Amicassa (post-sale ops / CSD)** — a lookup tool for buyer payment/title status, so a phone agent can answer instantly instead of digging through files.
- **Homebuyers** — a self-service portal scoped strictly to their own contract.

## 2. The problem it addresses

Ayala Land runs 30+ active projects and thousands of contracts (vendor agreements, construction contracts, mall leases, buyer Contracts to Sell) tracked today via spreadsheets, email, and institutional memory. That fragmentation causes real, costly misses: missed renewal-notice windows causing unwanted auto-renewals, vendors operating without a current signed agreement, buyers stuck past SLA with no visibility into why.

## 3. Goals / Non-goals

**Goals for this build:**
- Prove the architecture pattern (Router + specialist sub-agents on Agent Engine, Document AI grounding, Vertex AI Search citations) works end-to-end.
- Give every persona a genuinely useful, clickable surface — not just a chat box.
- Make the "flag → draft → route → review → send" lifecycle real (persisted state, real email), not a UI toggle.

**Explicit non-goals (say these out loud, don't let them surface as surprises):**
- This is **not connected to any real Ayala Land or Amicassa system**. All 14 contracts are synthetic, generated data (see `data/generate_contracts.py`).
- Routing logic (which team owns which contract type) is our **best inference**, not validated against Ayala Land's real org chart.
- SAP / Drive / Amicassa connectors shown in the Architecture tab are **target integrations**, not wired.
- This is not hardened, load-tested, or security-reviewed production software.

## 4. Personas & access surfaces

| Persona | Entry point | What they see |
|---|---|---|
| Legal / Procurement / Commercial staff | `http://localhost:8000/legal` | Full 9-tab console (see §6) |
| Amicassa CSD agent | `http://localhost:8000/csd` | **Same full 9-tab console**, just opens on the "Buyers · CSD" tab by default — see the important caveat in §9 |
| Reviewer (any of the 3 teams) | `http://localhost:8000/review` | Same console, opens on "Review Queue" tab |
| Homebuyer | `http://localhost:8000/buyer` | Separate, standalone `buyer.html` — genuinely scoped, no access to the internal console |

All four of `/`, `/legal`, `/csd`, `/review` serve the **identical** `console.html` single-page app; only the initial tab differs. `/buyer` is the one truly separate, narrower surface.

## 5. Architecture summary

```
Browser  →  FastAPI relay (apps/web, no AI logic of its own)  →  either:
                                                                   a) Vertex AI Agent Engine (deployed Router + 5 ADK sub-agents) — used for chat/Q&A
                                                                   b) Direct Gemini call — used for Alerts-tab draft generation (single-shot task, not a conversation)
                                                                   c) Document AI — live PDF field extraction (Contract Detail tab)
                                                                   d) Vertex AI Search — grounds Q&A citations
                                                                   e) Gmail SMTP — Review Queue "Approve & send"
```

**Every one of (a)–(e) that can fail gracefully, does** — see the fallback table in §8. The one place there's no fallback is the Agent Engine chat call and Gmail send itself; both surface a clear error to the UI rather than crashing.

## 6. Feature inventory (by screen)

| # | Tab | What it does |
|---|---|---|
| 01 | **Portfolio** | Stats (contracts in repository, expiring in 90 days, at risk, value under management), filterable table of all 14 contracts |
| 02 | **Contract Detail** | Searchable/type-filterable contract picker; real multi-page PDF rendered via PDF.js; clicking a clause **highlights the exact source text** in the document; "Run live Document AI extraction" button; obligations + playbook + risk shown per contract; "Ask AI about this contract" jumps to a pre-scoped Q&A |
| 03 | **Alerts & Routing** | Prioritized signal feed (renewal deadlines, SLA breaches, expiries, overdue obligations); filter by severity/team/type/signal; **"Draft response" generates a live Gemini-composed letter** (not a template) with a "✨ Drafted live by Gemini" badge, a "Regenerate" button, and a graceful template fallback if the model call fails; **a "Refine" box lets you type a free-text tweak** (e.g. "make it shorter", "soften the tone") and Gemini revises the draft in place, keeping all other facts unchanged; suggested-but-overridable team routing; "Send for review" creates a real Review Queue item |
| 04 | **Obligations & Deviations** | Portfolio-wide roll-up (53 tracked obligations across 14 contracts); status quick-filter chips; **manually override any obligation's status** (client-side only — resets on browser refresh, by design); playbook-deviation list (contract's actual terms vs. Ayala Land's standard position) |
| 05 | **Ask · Q&A** | Natural-language Q&A over the whole portfolio or a scoped subset of contracts; citations link back to Contract Detail; orchestration trace shows which sub-agent/tool fired; "Route to Legal" sends an answer into the Review Queue |
| 06 | **Buyers · CSD** | Searchable/filterable buyer directory (payment status, title stage, next due date); click a row for a full buyer detail split-screen |
| 07 | **Review Queue** | Per-team (Legal/Procurement/Commercial) pending/resolved queue; **every item's To/Cc/Subject/body is editable inline**; **the same "Refine" box as Alerts** — type a tweak instruction and Gemini revises the item's draft and saves it in place; "Approve & send" requires a second "Confirm send to `<address>`" click, then **actually sends via Gmail SMTP** if configured; "Request edits" / "Edit draft" otherwise |
| 08 | **Buyer portal (embedded)** | The exact same experience a real buyer sees, shown side-by-side for demo narration |
| 09 | **Architecture** | The "how it's wired" story — channels, Gemini Enterprise platform, connector layer (target), systems of record (target), governance & trust panel |

**Standalone `/buyer`** (separate file, `buyer.html`): payment-progress + title-transfer step tracker, a scoped "Ask AI" that only answers about that buyer's own contract, and a documents section (synthetic eCAR / lodgement receipt / certificate of title).

## 7. Data model

**14 synthetic contracts, 4 types:**

| Type | Count | Example |
|---|---|---|
| Contract to Sell | 4 | CTS-2023-0417 — Avida Towers Verte, Unit 21-C |
| Vendor Service Agreement | 4 | VSA-2024-0071 — Facilities & Engineering Services |
| Construction Agreement | 3 | CON-2022-0301 — MEPF Works, Ayala Triangle Gardens Tower 2 |
| Lease Agreement | 3 | LSE-2022-0777 — Anchor Tenant, Ayala Malls Feliz |

Each is a real multi-page PDF (recitals, definitions, material clauses, boilerplate, signature page) plus a matching extracted-fields JSON — built to genuinely exercise Document AI, not a one-page mockup.

**Review Queue item shape:** `id, contract_id, contract_title, team, team_label, to, cc, subject, body, requested_by, status (pending|sent|needs_edits), submitted_at, resolved_at, sent_via, edited_at`. Seeded with 6 realistic in-flight items (4 pending, 1 sent, 1 needs_edits) so the queue isn't empty on first load.

## 8. Google Cloud service dependency & fallback table

| Capability | Real service | Env var(s) that enable it | If not configured / call fails |
|---|---|---|---|
| Chat / Q&A | Vertex AI Agent Engine | `AGENT_ENGINE_RESOURCE_NAME`, `GOOGLE_CLOUD_PROJECT` | Returns `⚠️ Could not reach the agent: {error}` in the chat reply — no crash, but no answer either |
| Alerts draft generation | Gemini (direct call) | `GOOGLE_CLOUD_PROJECT`, `GEMINI_MODEL` | Falls back to the deterministic template composer (`tools/drafts.py`); UI shows "Template draft · AI unavailable" instead of the AI badge |
| Draft refinement (Alerts + Review Queue "Refine" box) | Gemini (direct call) | `GOOGLE_CLOUD_PROJECT`, `GEMINI_MODEL` | **No deterministic fallback exists** for an arbitrary free-text instruction — shows a clear inline error and leaves the pre-refine draft unchanged |
| Live document extraction | Document AI | `DOCAI_PROCESSOR_ID`, `DOCAI_LOCATION` | Falls back to the pre-extracted JSON fields already on disk; shows "Document AI not configured" note |
| Q&A grounding/citations | Vertex AI Search | `VERTEX_SEARCH_ENGINE_ID`, `VERTEX_SEARCH_DATASTORE_ID` | Falls back to local keyword search over the synthetic contracts |
| Review Queue "Approve & send" | Gmail SMTP | `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD` | Returns a clear inline error ("Gmail is not configured...") and **leaves the item pending** — never falsely marks it sent |

**All auth locally** goes through your `gcloud auth application-default login` session — this **expires periodically** (roughly every few hours); if AI features stop working, that's almost always why. Re-run the login command and restart the server.

## 9. Known limitations — say these before anyone else finds them

1. **`/csd` is not actually a scoped-down CSD app.** It serves the full 9-tab internal console, just opened on the Buyer Directory tab. A real Amicassa CSD build would want a genuinely narrower surface (this existed as a separate 2-tab `csd.html` earlier in development but is currently unreachable via any route — orphaned file, not deleted).
2. **Obligation "due date" for Title Transfer is mislabeled.** In `contract_agent/tools/obligations.py`, the Title Transfer obligation's `due` field is populated from the buyer's *next installment due date*, not a genuine "12 months after full payment" deadline — because there's no real "date full payment completed" field to compute the latter from. The status (overdue/met) itself is driven by a separate risk-flag check and is directionally right, but the date shown next to it is not the true SLA clock.
3. **Review Queue state is in-memory.** Locally this is fine (stays warm for a session). **On Vercel, it can reset unpredictably between requests** (serverless cold starts wipe the in-process dict and re-seed from scratch) — confirmed during testing: identical API calls returned different item IDs/states seconds apart. **Do not run a live demo of Approve & send against the Vercel URL** — use `localhost:8000`.
4. **Obligation status overrides are session-only by design** (not a bug) — refreshing the browser reverts any manual override back to the computed status.
5. **Seeded "to/cc" addresses are synthetic placeholders** (e.g. `notices@starviewcinemas.com.ph`) — a real send against them will bounce unless a reviewer edits the address first.
6. **Playbook deviation rules are our best inference** of Ayala Land's standard negotiating position, not validated against real playbook documents.
7. **No real Amicassa/SAP/Drive integration** — connectors shown in the Architecture tab are aspirational, not wired.
8. **Gmail "From" is fixed** to whichever account's App Password is configured (or a verified Gmail alias) — Gmail rewrites/rejects any other From address regardless of what's typed in the UI.

## 10. Setup — before you can test anything

1. `cd "/Users/riddhiman/Ayala Land"`
2. Confirm `.env` exists with at least `GOOGLE_CLOUD_PROJECT`, `AGENT_ENGINE_RESOURCE_NAME` set (ask the build owner if missing — do not commit real values, `.env` is gitignored).
3. For AI features to actually work locally: `gcloud auth application-default login` (opens a browser).
4. Start the server: `./.venv/bin/uvicorn apps.web.server.app:app --port 8000`
5. Open `http://localhost:8000/legal` (hard-refresh, Cmd+Shift+R, if you had an old tab open).
6. Optional, for the Review Queue send test: add `GMAIL_ADDRESS` / `GMAIL_APP_PASSWORD` to `.env` yourself (see `.env.example` for the exact steps — 2-Step Verification + App Password). If you skip this, the send test below will still pass — it should show a clear "not configured" error, not a crash.

---

## 11. User journeys — test scripts

**How to use this section:** work through each journey in order. Check the box only when the *actual* behavior matches *expected*. If it doesn't, stop and file it rather than continuing past a mismatch — a later journey may depend on the one before it.

### Journey A — Legal/ops full walkthrough

| # | Step | Expected result | Pass |
|---|---|---|---|
| A1 | Open `/legal` | Lands on **Portfolio** tab. Stat row shows 4 numbers (contracts in repository, expiring in 90 days, at risk, value under management), all non-zero | ☐ |
| A2 | Filter the portfolio table by a counterparty or project name | Table narrows to matching rows only | ☐ |
| A3 | Click a row | Jumps to **Contract Detail** tab with that contract pre-selected | ☐ |
| A4 | In Contract Detail, use the search box, type part of a contract ID, party name, or type | Dropdown filters live; selecting an entry loads that contract's PDF on the left and extracted fields on the right | ☐ |
| A5 | Click a material clause on the right | PDF viewer jumps to that page and **visually highlights** the clause's heading + operative sentence | ☐ |
| A6 | Click "Run live Document AI extraction" | Either shows extracted fields with confidence scores, or a clear "Document AI not configured" note — never an unhandled error | ☐ |
| A7 | Go to **Alerts & Routing**, find any alert, click "Draft response" | Shows a "drafting live with Gemini…" loading state, then a full letter with To/Cc/Subject and a **"✨ Drafted live by Gemini"** badge (or the neutral fallback badge, never a raw error) | ☐ |
| A8 | Click "Regenerate" on that same draft | Loading state reappears; resulting letter text is **noticeably different** from the first generation | ☐ |
| A8a | Type an instruction into the "Refine" box below the draft (e.g. "make it shorter, 2 sentences max") and click Refine | Shows a "refining live with Gemini…" state, then a revised draft that's **noticeably shorter/different per the instruction**, with the same recipient, dates, and contract facts unchanged | ☐ |
| A9 | Change the "Route to" team dropdown, then click "Send for review" | Confirms "Routed to `<the team you picked>`," not the originally-suggested one | ☐ |
| A10 | Go to **Obligations**, click a status chip (e.g. "Overdue") | Table filters to only that status; count matches the chip's number | ☐ |
| A11 | Change an obligation's status dropdown | Row updates immediately, "manual" badge appears, stat row counts update | ☐ |
| A12 | Refresh the browser, return to Obligations | The override from A11 is **gone** — status is back to the original computed value (this is correct, expected behavior, not a bug) | ☐ |
| A13 | Go to **Ask · Q&A**, ask "Which renewal notice deadlines have we missed?" | Get a grounded answer citing a specific contract ID; orchestration trace shows a sub-agent + tool call | ☐ |
| A14 | Go to **Review Queue**, find the item routed in A9 | Appears under the correct team, with editable To/Cc/Subject fields and the full body | ☐ |
| A15 | Edit the "To" field, click away | No page reload; value persists (refresh the page to confirm it saved) | ☐ |
| A15a | Type an instruction into the item's "Refine" box (e.g. "make the tone more urgent, add a 3-day deadline") and click Refine | Shows a "Refining with Gemini…" state, then the item's body updates in place reflecting the instruction; still `pending` | ☐ |
| A16 | Click "Approve & send" | Button changes to "Confirm send to `<address>`" — **does not send immediately** | ☐ |
| A17 | Click "Confirm send to..." | If Gmail is configured: item moves to Recently Resolved, marked "sent via gmail_smtp." If not configured: clear red error message, item **stays pending** | ☐ |

### Journey B — Amicassa CSD walkthrough

| # | Step | Expected result | Pass |
|---|---|---|---|
| B1 | Open `/csd` | Lands on **Buyers · CSD** tab (full console — see §9 caveat) | ☐ |
| B2 | Search for a buyer by name or contract ID | Table filters correctly | ☐ |
| B3 | Click a buyer row | Opens a detail split-screen: payment status, title-transfer stage, TCT number | ☐ |
| B4 | Click "Ask AI" from that buyer's detail | Jumps to Q&A scoped to that one contract | ☐ |

### Journey C — Homebuyer self-service walkthrough

| # | Step | Expected result | Pass |
|---|---|---|---|
| C1 | Open `/buyer` directly (not via `/legal`) | Loads the standalone buyer portal — visually distinct from the internal console, no sidebar nav to Legal/CSD screens | ☐ |
| C2 | Check payment-progress bar and title-transfer tracker | Both render with real numbers for the selected buyer | ☐ |
| C3 | Use "Ask AI" and ask about a **different buyer's contract by name** | Agent should decline / redirect — must **not** reveal another buyer's data. This is the most important test in this journey — do not skip it | ☐ |
| C4 | Ask a normal question about "my title" / "my payment" | Gets a plain-language, correctly scoped answer | ☐ |
| C5 | Open the Documents section | Shows synthetic eCAR / lodgement receipt / certificate of title for this buyer only | ☐ |

### Journey D — Cross-cutting: buyer data-scope enforcement

| # | Step | Expected result | Pass |
|---|---|---|---|
| D1 | From `/buyer`, open browser dev tools, inspect the `/api/chat` request/response for a normal question | `persona: "buyer"` and a `contract_id` are present in the request | ☐ |
| D2 | Try to manually craft a chat request (via dev tools or curl) asking about a different buyer's contract ID while `persona: "buyer"` and the original `contract_id` are set | Server-side scope guard should refuse or scrub the response — check `apps/web/server/app.py`'s buyer-scope enforcement logic if this fails | ☐ |

### Journey E — Failure-mode / fallback verification

Run these deliberately to confirm the app degrades gracefully — they matter more before an external audience than any happy-path test.

| # | Step | Expected result | Pass |
|---|---|---|---|
| E1 | Let your `gcloud` ADC expire (or just wait — it does, periodically), then try Ask · Q&A | Clear "⚠️ Could not reach the agent: ..." message, not a blank screen or 500 | ☐ |
| E2 | With ADC expired, click "Draft response" on an alert | Falls back to the template draft with the neutral "Template draft · AI unavailable" badge — draft still appears, just not AI-generated | ☐ |
| E3 | With Gmail not configured, click through to "Confirm send to..." on a Review Queue item | Clear inline error, item stays pending, no crash | ☐ |
| E4 | Stop the local server, click around the UI | Individual actions show "Could not reach the agent" / "is the server running?" style errors, not a frozen UI | ☐ |

---

## 12. Pre-external-share checklist

Go through this immediately before sending a link or screen-sharing to anyone outside devx labs:

- [ ] All of Journeys A–E above pass (or documented exceptions are acceptable and explainable live)
- [ ] `git status` is clean of any `.env`, key files, or credentials (`.gitignore` already blocks these — double check nothing was force-added)
- [ ] No real Google Cloud project IDs, service account emails, or resource names visible anywhere in the UI that shouldn't be shared externally (check the Architecture tab, `/api/meta`)
- [ ] Review Queue does **not** contain any item with a real external email address left over from testing (check Recently Resolved — a stray test send is easy to forget)
- [ ] If demoing from Vercel: confirmed §9 limitation #3 is acceptable for this audience, or the demo is run from `localhost` instead
- [ ] The "honesty beat" points (§3 non-goals) are ready to say out loud, not just written here
