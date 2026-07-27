# Ayala Land Contract & Legal Agent — Storyline & Flows

_A presenter's guide: the narrative arc, who does what, and how it works underneath. Written against the build as it stands — verified against the live routes, section headers, and backend modules rather than assumed._

---

## 1. The Storyline

**The problem, in one sentence:** Ayala Land runs 30+ active projects and thousands of vendor, tenant, construction, and buyer contracts through a fragmented mix of spreadsheets, email, and manual tracking via Amicassa — and real money and legal exposure hide in that fragmentation. A lease can silently auto-renew for five years because nobody caught a 180-day notice window. A vendor's SLA can breach for a full quarter before anyone notices. A homebuyer can sit past the standard 12-month title-transfer SLA with zero visibility into why.

**The pitch, in one sentence:** one Router agent, five specialists, deployed on Vertex AI Agent Engine, grounded in real documents via Document AI and Vertex AI Search — giving Legal a command center, Amicassa a lookup tool, buyers a self-service portal, and every team a real approval workflow before anything goes external.

### The walkthrough (mapped to the actual screens)

1. **Open `/legal`, land on Portfolio.** The "before" picture becomes visible in one glance — total contracts, how many expire in 90 days, how many are flagged at risk, total value under management. This alone is the value prop: visibility that didn't exist before.

2. **Click into Contract Detail & Extraction.** Pick a real, multi-page contract (12–16 pages, not a one-page summary sheet) and watch Document AI parse it live, in front of the audience, pulling structured fields with confidence scores. This directly answers the skepticism a technical stakeholder will have about a "generic Gemini demo" — it's reading an actual document, not looking up a database.

3. **Click into Alerts & Routing.** The emotional core of the demo: a lease that auto-renewed for five years because a 180-day non-renewal notice window was missed months ago. Click "Draft response" and watch Gemini compose the letter live, grounded in that contract's actual dates and clauses — not a canned template — then edit it if needed and route it to the correct team (Legal, Procurement, or Commercial, decided automatically by contract type).

4. **Click into Obligations & Deviations.** This is the "beyond a search box" moment: not just what a clause says, but *who owes what, by when, and is it done* — every tracked obligation portfolio-wide, plus every place a contract's actual terms deviate from Ayala Land's standard negotiating position (the "uncapped indemnity we caught before it became a problem" story).

5. **Switch to Review Queue.** Pick a team (Legal / Procurement / Commercial) and show the item just routed sitting there — full draft, requester, timestamp. Approve & send it, or show the edit-in-place / request-edits loop. This closes the flag → draft → route → review → resolve cycle with a real, persisted state transition — not a UI toggle that resets on refresh.

6. **Switch to Buyer Directory.** This is Amicassa's actual day job: a buyer calls in confused about their title. Type a name, get the real reason (e.g., two installments in arrears) instantly instead of digging through files.

7. **Switch to Buyer Portal · external view.** The same underlying agent, scoped tightly to one buyer's own contract — a payment-progress bar, a visual title-transfer step tracker (which government bureaucratic stage it's stuck at), self-service so the buyer never needs to call.

8. **Close on How It's Wired.** Pull back the curtain: one Router agent and five specialist sub-agents built with the Agent Development Kit, deployed on Vertex AI Agent Engine, grounded via Document AI and Vertex AI Search — a genuine multi-agent architecture, not five scripts glued together.

### The honesty beat (say this out loud, don't wait to be asked)

- Sample/synthetic contracts, not production data.
- Routing logic (which team owns which contract type) is our best inference, pending validation against Ayala Land's actual org chart.
- SAP / Drive / Amicassa connectors shown in the architecture are target integrations, not wired yet.
- Any platform-level gaps discovered along the way (e.g., a Google Cloud service not yet supporting a specific region) are worth raising directly with Google — a sign of real engineering rigor, not something to paper over.

---

## 2. User Flows

Two layers exist on purpose: a **unified internal console** (`/legal`) for Legal/ops staff and for presenting the whole system in one place, and **narrow, single-purpose apps** (`/csd`, `/buyer`, `/review`) that mirror what an actual daily user of that role would use — fewer tabs, one job.

### Legal / ops staff — `/legal` (9 tabs)

| Tab | What they do |
|---|---|
| **Portfolio** | Scan headline stats, filter the table by counterparty/project, click a row to jump into Contract Detail |
| **Contract Detail & Extraction** | Review the real embedded PDF, click a clause to jump the viewer to its exact page, run live Document AI extraction on demand |
| **Alerts & Routing** | Filter by team / contract type / signal source, review the prioritized list, edit a drafted response, route it to the right team |
| **Obligations & Deviations** | Filter by status (overdue / due soon / in progress / upcoming / met), see every playbook deviation flagged across the portfolio |
| **Ask the Portfolio** | Open natural-language Q&A, grounded with citations, route any answer to Legal |
| **Buyer Directory** | The Amicassa view, embedded — look up any buyer without leaving the console |
| **Review Queue** | Process items routed to any team, from the same screen |
| **Buyer Portal · external view** | See exactly what a buyer sees, side by side with the staff view, for demo narration |
| **How It's Wired** | The architecture story — Router, 5 sub-agents, Google Cloud services |

### Amicassa CSD agent — `/csd` (2 tabs, real daily-use tool)

1. **Buyer Directory** — stats (in arrears / title in progress / complete), searchable table, click a row to jump into Chat pre-loaded with that buyer.
2. **Ask the Agent** — type a buyer's name or contract number mid-call, get an instant, accurate answer to relay.

### Homebuyer — `/buyer` (self-service, scoped to one contract)

- **My Property** — contract summary, a real payment-progress bar, a visual title-transfer step tracker.
- **FAQ** — plain-language glossary for jargon they'll hit (turnover vs. title transfer, eCAR, Maceda Law grace period).
- **Ask a Question** — always scoped to their own contract only, never another buyer's data.

### Reviewer (Legal / Procurement / Commercial) — `/review`

1. Pick a team (remembered across visits).
2. See a live pending-count badge per team.
3. Review each item: full draft, requester, submitted time.
4. **Approve & send** (marks Sent, timestamped) / **Request edits** (flagged back) / **Edit draft** inline before approving.
5. See resolution history in "Recently resolved" — search across contract, title, or draft text.

---

## 3. Product Flow (what actually happens, end to end)

**The architecture in one line:** the browser talks to a thin FastAPI relay with no AI logic of its own, which calls a Vertex AI Agent Engine deployment — a Router agent that delegates to five specialists (Ingestion, Clause-Extraction, Renewal-Watcher, Q&A, Title-Status), each grounded in either Document AI, Vertex AI Search, or plain deterministic Python.

**A concrete request, traced:** *"Which renewal deadlines have we missed?"*

1. Browser → relay: the message, as typed.
2. Relay → Agent Engine: forwarded as-is.
3. **Router** (Gemini reasoning, on Google Cloud): recognizes this as a renewal question → delegates to Renewal-Watcher.
4. **Renewal-Watcher**: calls its tool — pure Python date math against every contract, no LLM involved.
5. **Renewal-Watcher** (Gemini again): turns the raw list into a prioritized answer with owners assigned.
6. Answer streams back with a trace of which agent and tool fired — that's the Orchestration panel in the UI.

**What's deterministic vs. generative** (this distinction matters for the pitch — cheap, instant, and auditable where it can be, generative only where judgment is genuinely needed):

| Deterministic (plain Python, no LLM) | Generative (Gemini) |
|---|---|
| Portfolio stats, expiry/SLA/renewal-deadline checks | Router's delegation decision (via Agent Engine) |
| Obligation tracking (owner, due date, status) | Drafted recommendations and responses (direct Gemini call, live per click — falls back to a template only if the call fails) |
| Playbook-deviation scoring (contract vs. standard terms) | Open-ended Q&A synthesis (via Agent Engine) |
| Review-queue state transitions | — |

**Data model:** 14 synthetic contracts across four types (Contract to Sell, Vendor Service Agreement, Construction Agreement, Lease Agreement), each rendered as a genuine multi-page PDF (12–16 pages: recitals, definitions, key terms, material clauses, standard boilerplate articles, signature page) — fuel for Document AI, not a one-page mockup.

**The review queue is real state, not UI decoration:** submissions, approvals, and edits are server-side records with timestamps and status transitions (pending → sent / needs-edits). It's in-memory for this demo and resets on server restart — a production build would back it with a real datastore, and that's said plainly on the screen itself rather than hidden.
