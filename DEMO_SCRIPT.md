# Ayala Land Contract & Legal Agent — 30-Minute Demo Script

_A presenter's playbook: what to say, what to click, which terms to define, and the exact examples to use. Grounded in the live build (14 synthetic contracts, `/legal` `/csd` `/buyer` `/review`). Times are a guide — with Q&A the whole thing flexes to ~30 min._

---

## 0. Before you walk in (setup checklist)

- [ ] Local server running: `http://localhost:8000/legal` (and `/csd`, `/buyer`, `/review` in separate tabs, pre-loaded).
- [ ] Hard-refresh every tab so the latest UI is live.
- [ ] Have `LSE-2022-0777` (StarView Cinemas) ready as your hero story.
- [ ] Know today's demo date: **24 July 2026** (the app computes "days missed / days left" from this).
- [ ] One line you must land in the first 60 seconds and the last 60 seconds: **"One agent, grounded in your actual documents, giving every team — Legal, Amicassa, and the buyer — the same trusted answer."**

**Golden rule of the demo:** you are not selling a chatbot. You are selling *visibility and control over contract risk that today is scattered across spreadsheets, email, and people's heads.* The AI is how you get there, not the point itself.

---

## 1. Open — the problem, in their language (0:00–0:03)

> "Ayala Land runs 30-plus active projects — residential, malls, offices, estates — and underneath them are thousands of contracts. Vendor service agreements, construction agreements, mall leases, and Contracts to Sell with individual homebuyers. Today the status of those contracts lives in spreadsheets, in email threads, and in the memory of the person who negotiated them.
>
> That fragmentation costs real money and creates real legal exposure. A mall lease can auto-renew for five years because nobody caught the notice window. A vendor can operate for months without a signed agreement. A homebuyer can wait past your own title-transfer SLA with no visibility into why. None of these are hypothetical — I'll show you each one, live, in the next 25 minutes."

**Why this works:** you're naming *their* four contract types and *their* failure modes before touching a screen. You sound like you've seen their operation.

**Term to plant early (say it once, naturally):**
- **Amicassa** — Ayala Land's shared-services / BPO arm that handles post-sale operations: buyer servicing, documentation, taxes, and titling. "Legal owns the contracts; Amicassa runs the day-to-day after a sale closes. Both need the same answers — that's a theme you'll see throughout."

---

## 2. Portfolio — the "before" becomes visible (0:03–0:05)

**Screen:** `/legal` → **Portfolio** (landing tab).

**Do:** Let the headline stats sit on screen. Point at each.

> "This is the whole book in one glance — contracts under management, how many expire in the next 90 days, how many are flagged at risk, and total value under management across counterparties. Right now, nobody at Ayala Land has this single view. This screen alone is the value proposition: visibility that didn't exist before."

**Do:** Filter the table by counterparty or project to show it's real, queryable data, not a picture.

> "Fourteen contracts here are synthetic for the demo, but they're modeled on your real structure — four types, real projects like BGC, Nuvali, Ayala Malls."

**Transition:** "Let's open one and see what the agent actually reads."

---

## 3. Contract Detail & Extraction — technical credibility (0:05–0:10)

**Screen:** **Contract Detail** tab. In the searchable picker, type **"Meridian"** → select **LSE-2023-0122 — Meridian BPO Services / Ayala North Exchange**.

**Do:** Let the real, multi-page PDF render on the left (19 pages).

> "This is a genuine multi-page lease — recitals, definitions, material clauses, boilerplate, signature page — not a one-paragraph summary. On the right, the agent has already pulled the structured fields: parties, effective date, expiry, value, payment terms, the notice deadline."

**Do:** Click the **"Run live Document AI extraction"** button.

> "That was **Document AI** — Google's document-parsing service — reading the actual PDF and pulling fields with confidence scores. This is the answer to the fair question every technical stakeholder asks: *'Isn't this just ChatGPT guessing?'* No. It's reading your document."

**Do:** Click a material clause (e.g. **PEZA Compliance** or **Security Deposit**). The PDF viewer jumps to the page and **highlights that exact clause** in the document.

> "When I click a clause, it highlights the source text in the document itself — the heading and the operative sentence. So an answer is never floating; it's always traceable back to the page and paragraph it came from. For a Legal team, that traceability is the difference between 'interesting' and 'usable.'"

**Terms to define here (as they appear on screen):**
- **PEZA** — Philippine Economic Zone Authority; a tenant like a BPO maintains "locator" status for tax incentives — a lease clause worth tracking.
- **CPI-linked escalation** — rent that rises with inflation; the kind of term the agent surfaces so you don't miss a rate change.

**Transition:** "Extraction is table stakes. The real value is when the agent tells you what needs *action*. That's the next screen."

---

## 4. Alerts & Routing — the emotional core (0:10–0:15)

**Screen:** **Alerts & Routing** tab. This is your hero moment — slow down here.

**Do:** Find the alert for **LSE-2022-0777 — StarView Cinemas, Ayala Malls Feliz**.

> "Here's the one that should make a Legal head sit up. This is a cinema anchor lease at Ayala Malls Feliz. The non-renewal notice window closed on **12 February 2026** — that's about **160 days ago**. Because nobody sent notice in time, this lease **auto-renewed for another five years** on terms Ayala Land might not have wanted to keep. That is exactly the kind of silent, expensive event that falls through the cracks today. The agent caught it and pushed it to the top."

**Do:** Click **"Draft response"** on that alert — it expands (accordion) into a full drafted communication.

> "The agent doesn't just flag it — it drafts the response, grounded in the specific clauses. Here's the notice letter, addressed correctly, citing the exact lease sections. A lawyer edits and approves; they don't start from a blank page."

**Do:** Point at the **"Suggested team"** dropdown and the **Route to** selector.

> "The agent suggests who should own this — Legal, Procurement, or Commercial — based on the contract type. But it's a *suggestion*; the user can override it. Watch — I'll route it."

**Do:** Click **Send for review**. It confirms "Routed to [team] · pending review."

> "That didn't just change a label on screen. It created a real, tracked task in that team's review queue. Nothing goes out externally until a human approves it. I'll show you the receiving end shortly."

**Two more alerts to name quickly (don't dwell — just prove breadth):**
- **VSA-2024-0071 — MetroClean, Ayala Malls Manila Bay:** *"SLA breach — Q2 adherence 96.8%, two critical incidents past the response window. That's a service-credit conversation with the vendor."*
- **VSA-2022-0498 — GreenScape, Ayala Alabang:** *"This vendor is operating **without a current signed agreement**. That's pure risk exposure — no contract, but work continuing."*

**Terms to define here:**
- **SLA** — service-level agreement; the performance the vendor commits to (e.g. guard fill rate, cleaning response time).
- **Liquidated damages (LD)** — pre-agreed penalty for missed milestones, common in **construction agreements** (e.g. TerraForm is "3 weeks behind, LD clause at risk").

---

## 5. Obligations & Deviations — beyond a search box (0:15–0:18)

**Screen:** **Obligations** tab.

> "A search box tells you what a clause *says*. This tells you **who owes what, by when, and whether it's done** — across the entire portfolio."

**Do:** Click the status chips — **Overdue**, **Due soon** — to filter the table.

> "Every tracked obligation, sorted by urgency. Overdue in red, due-soon in amber. Owner, due date, status — the operational layer Legal and Amicassa actually run on."

**Do:** Scroll to **Playbook deviations**.

> "This is the part a GC will love. A **playbook** is Ayala Land's standard negotiating position — say, liability capped at 12 months' fees, or a 90-day renewal notice. A **deviation** is where a *signed* contract drifts from that standard. This is how you catch an uncapped indemnity or a shortened notice window *before* it becomes the next auto-renewal surprise."

**Say the honest caveat here:** *"The playbook rules here are our best inference of a standard position — in a real engagement we'd calibrate these against your actual negotiating guidelines."*

**Transition:** "Everything so far the agent surfaced proactively. Now let me just *ask* it a question in plain English."

---

## 6. Ask · Q&A — grounded natural language (0:18–0:20)

**Screen:** **Ask · Q&A** tab.

**Do:** Click the suggested prompt **"Which renewal notice deadlines have we missed?"** (or type it).

> "Plain-English question, across the whole portfolio."

**Do:** Wait for the answer. It routes to a specialist and cites sources.

> "Notice two things. First, the answer **cites the specific contracts** — it links back to StarView's lease. Second — over here in the orchestration trace — you can see it wasn't one big model. A **router** read my question and handed it to a **renewal specialist**, which ran a tool and came back with the grounded answer. I'll explain that architecture in a moment."

**Do:** Show the **scope picker** — select one or more documents.

> "I can also scope the conversation to a single contract or a chosen set — useful when a lawyer is deep in one deal and doesn't want cross-contamination from others."

**Transition:** "So far this is the internal Legal view. But the same agent serves two more audiences — and this is where the Ayala Land group structure gets elegant."

---

## 7. Amicassa CSD + the Buyer Portal — the group story (0:20–0:24)

**Screen:** **Buyers · CSD** tab (or switch to the `/csd` tab).

> "This is Amicassa's actual day job. A homebuyer calls in confused about their title. The agent lets a CSD rep answer instantly instead of digging through files."

**Do:** In the buyer directory, click **Maria Isabel R. Santos (CTS-2023-0417)**.

> "Here's a real scenario. Maria is 39 of 60 installments in, current on payments, unit turned over — but her title transfer is **exceeding the standard 12-month SLA**. The agent shows exactly *why*: it's stuck at **'Documentary Stamp Tax paid; awaiting BIR eCAR.'** The rep can tell her precisely where it is, in one sentence."

**Terms to define here — this is your industry-fluency moment:**
- **Contract to Sell (CTS)** — the installment sale contract with a homebuyer; title stays with the developer until conditions are met.
- **Turnover vs. Title Transfer** — turnover is handing over the unit to live in; title transfer is the legal transfer of ownership. *"They're not the same, and buyers constantly confuse them — the agent handles that."*
- **BIR** — Bureau of Internal Revenue. **DST** — Documentary Stamp Tax. **eCAR** — electronic Certificate Authorizing Registration; BIR's clearance that taxes are paid, required before the title can move. **Registry of Deeds (RoD)** — the government office that annotates and issues the new title. **TCT** — Transfer Certificate of Title.
- **Maceda Law (RA 6552)** — the law protecting installment buyers (grace periods, cash-surrender value). *Relevant to the Aquino buyer (CTS-2024-1188), who is in arrears.*

**Screen:** Switch to `/buyer` (**Buyer Portal**).

> "And here's the same agent, pointed outward — the self-service portal a buyer sees. A payment-progress bar, a visual title-transfer tracker showing which government stage they're stuck at, and now an **Ask AI** where the buyer can ask about **their own contract only** — never anyone else's data. Same underlying agent, tightly scoped. The buyer never sees Amicassa or the internal machinery — one Ayala Land front door."

**Do:** In the buyer's **Ask AI**, ask something like *"When will I get my title?"* to show the scoped, plain-language answer.

**Transition:** "Let me close the loop on that item I routed earlier."

---

## 8. Review Queue — the loop closes (0:24–0:26)

**Screen:** `/review` tab. Pick the team you routed to (e.g. **Legal** or **Commercial**).

> "This is the receiving end. The StarView item I routed is sitting here — full draft, who requested it, when. The reviewer can **approve and send**, **request edits**, or **edit the draft inline** before approving."

**Do:** Click **Approve & send** on the routed item.

> "That's a real, persisted state change — pending to sent, timestamped. So the full lifecycle is closed: the agent flags it, drafts it, routes it, a human reviews it, and only then does anything go out. That human-in-the-loop step is deliberate — for legal communications, nothing should ever auto-send."

**Honest caveat:** *"In this demo the queue is in-memory and resets on restart — production would sit on a real datastore. We call that out on the screen itself rather than hide it."*

---

## 9. How it's wired — Gemini Enterprise credibility (0:26–0:28)

**Screen:** **Architecture** tab.

> "Everything you saw runs on **Google's Gemini Enterprise stack**. Let me pull back the curtain, because the architecture is the reason this is trustworthy, not just impressive."

Walk the diagram, naming the Google services:
- **Agent Development Kit (ADK)** — how the multi-agent system is built: one **Router agent** and five specialists (Ingestion, Clause-Extraction, Renewal-Watcher, Q&A, Title-Status). *"It's a genuine multi-agent architecture — not five prompts glued together. The router delegates; the specialists each do one job."*
- **Vertex AI Agent Engine** — Google's managed runtime the agents are *deployed* on. *"It's not running on my laptop; it's a hosted, scalable Google Cloud service."*
- **Document AI** — parses the source PDFs into structured fields (what you saw in Contract Detail).
- **Vertex AI Search** — grounds the Q&A in your actual documents and returns citations. *"This is why answers link back to a contract and clause instead of hallucinating."*

**The line that earns technical trust:**
> "The design principle is: **use cheap, instant, auditable logic wherever we can, and the generative model only where judgment is genuinely needed.** Portfolio stats, deadline math, obligation tracking, playbook scoring — that's plain, deterministic code. The model is used for routing, drafting, and open-ended Q&A. That keeps it fast, cheap, and defensible."

---

## 10. Honesty beat + close (0:28–0:30)

**Say this out loud — don't wait to be asked. It builds more trust than a flawless facade:**

> "Three honest notes. One: these are synthetic contracts, not your production data. Two: the routing rules — which team owns which contract type — are our best inference, to be validated against your real org chart. Three: connectors to SAP, Drive, and Amicassa's systems are shown as target integrations; they're the next build phase, not wired today."

**Close on the one sentence:**
> "But the core is real and running on Gemini Enterprise today: one agent, grounded in your actual documents, giving Legal a command center, Amicassa a lookup tool, and every buyer a self-service window — the same trusted answer, everywhere. The question I'd leave you with is: which of these — the renewal misses, the vendor SLAs, or the buyer title backlog — is costing you the most right now? Because that's where we'd start."

Then stop talking and let them react.

---

## Appendix A — Term cheat sheet (for Q&A confidence)

| Term | One-line meaning |
|---|---|
| **Amicassa** | Ayala Land's shared-services/BPO arm; post-sale ops, docs, taxes, titling |
| **Contract to Sell (CTS)** | Installment sale to a homebuyer; developer holds title until conditions met |
| **Turnover** | Physical handover of the unit (move-in) |
| **Title transfer** | Legal transfer of ownership (separate from turnover) |
| **TCT** | Transfer Certificate of Title |
| **BIR** | Bureau of Internal Revenue |
| **DST** | Documentary Stamp Tax |
| **eCAR** | Electronic Certificate Authorizing Registration (BIR tax clearance for transfer) |
| **Registry of Deeds (RoD)** | Government office that annotates/issues title |
| **Maceda Law (RA 6552)** | Protects installment buyers — grace periods, cash surrender value |
| **PEZA** | Philippine Economic Zone Authority; tenant locator/tax-incentive status |
| **SLA** | Service-level agreement (vendor performance commitment) |
| **Liquidated damages (LD)** | Pre-agreed penalty for missed milestones (construction) |
| **Defects-liability period** | Post-completion window where a contractor must fix defects |
| **ADK** | Agent Development Kit — how the multi-agent system is built |
| **Vertex AI Agent Engine** | Managed Google Cloud runtime the agents run on |
| **Document AI** | Google service that parses PDFs into structured fields |
| **Vertex AI Search** | Grounds answers in real documents; returns citations |

## Appendix B — The five example contracts to have loaded

| Contract | Story to tell |
|---|---|
| **LSE-2022-0777 · StarView Cinemas** | Hero: missed 180-day notice → auto-renewed 5 years |
| **VSA-2024-0071 · MetroClean** | Vendor SLA breach (96.8%, 2 critical incidents) |
| **VSA-2022-0498 · GreenScape** | Operating with **no current signed agreement** |
| **CTS-2023-0417 · Maria Isabel Santos** | Title past 12-month SLA — stuck awaiting BIR eCAR |
| **CTS-2024-1188 · Aquino** | Buyer in arrears → Maceda Law grace-period territory |

## Appendix C — Likely questions & crisp answers

- **"Does it hallucinate?"** — "Answers are grounded via Vertex AI Search and cite the source clause; the deterministic parts (dates, stats, obligations) are plain code, not the model. Where the model drafts, a human approves before anything sends."
- **"Where does our data live / is it secure?"** — "It runs in Google Cloud on Vertex AI — your tenant, your controls. Nothing trains a public model. In production we'd deploy in your Google Cloud org with your IAM."
- **"How does it connect to our real systems (SAP, Drive)?"** — "Those are target connectors — the next phase. Today it's grounded on documents we ingest; the architecture is built to plug those sources in."
- **"How long to a real pilot?"** — "The agent architecture and personas exist. A pilot is mostly: ingest a real contract set, calibrate the playbook to your standards, and validate routing against your org. Weeks, not quarters, to a scoped pilot."
- **"Why Gemini Enterprise vs. building our own?"** — "You get the managed runtime, Document AI, and grounded search out of the box, deployed in your cloud — so we spend time on *your* contract logic, not on infrastructure."
- **"What about the other vendors pitching?"** — Don't bash them. "The differentiator you just saw is grounding and traceability — every answer links to your document — plus the multi-persona design that serves Legal, Amicassa, and the buyer from one agent."

## Appendix D — Timing & recovery

- **Total:** ~28 min presented + buffer → fits 30 with light Q&A. If they interrupt with questions (good sign), drop Section 5 (Obligations) or 8 (Review Queue) to protect the hero (Section 4) and the architecture (Section 9).
- **If the live agent is slow/unreachable:** the data screens (Portfolio, Contract Detail, Alerts, Obligations, Buyer Portal) are all local and instant — lean on those and narrate the Q&A rather than waiting on a spinner. Say plainly: "The chat calls the live hosted agent; let me show you the grounded data screens while it thinks."
- **Never** click into an empty/loading state and go silent. Keep narrating the business value; the screens are the proof, the talk track is the sale.
