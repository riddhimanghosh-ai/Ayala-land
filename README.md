# Ayala Land — Contract & Legal Agent (Gemini Enterprise)

A working demo of **agentic contract intelligence** for Ayala Land's post-sales
operations, built on **Gemini Enterprise** (ADK + Vertex AI). A Router agent
dispatches to five specialist sub-agents, served through three persona consoles.

> Synthetic demo data — all parties, figures, and titles are fictional.
> Confidential: devx labs × Google Cloud.

## Monorepo layout

Two independently deployable apps, sharing one library and one dataset:

```
/
├── contract_agent/         shared library — used by BOTH apps below
│   ├── agent.py            root_agent = the Router (ADK-specific)
│   ├── sub_agents/         the 5 specialists (ADK-specific)
│   ├── prompts.py          instructions + guardrails (ADK-specific)
│   ├── gcp_auth.py         credential helper (service-account JSON for hosted envs)
│   ├── config.py           env-driven config (no ADK dependency)
│   └── tools/              pure-Python tool functions (no ADK dependency)
├── data/                   synthetic contracts — generator, PDFs, extracted JSON
├── apps/
│   ├── agent/              → deployed to Vertex AI Agent Engine (Google Cloud)
│   │   ├── scripts/        provisioning + deploy tooling
│   │   └── requirements.txt   (includes google-adk)
│   └── web/                → deployed to Vercel (or any Python host)
│       ├── server/app.py   FastAPI; calls the deployed agent REMOTELY
│       ├── frontends/      Legal console, CSD console, Buyer portal
│       ├── vercel.json
│       └── requirements.txt   (no google-adk — thin, fast cold starts)
└── requirements.txt        dev convenience: installs both apps' deps locally
```

**Why split this way:** the AI reasoning (`apps/agent`) and the web surface
(`apps/web`) have very different hosting needs. `apps/agent` is deployed once
to Google Cloud whenever agent logic changes. `apps/web` calls that deployed
resource over the network for chat — it never re-runs the ADK Router
in-process, so it never needs `google-adk` installed. That keeps it light
enough for serverless hosting (Vercel) with fast cold starts, and decouples
"improve the agent" from "improve the UI" as two separate deploys.

## Architecture

```
                         ┌──────────────────────────────┐
   3 persona UIs ──HTTP──▶  apps/web (FastAPI)           │
  Legal · CSD · Buyer     │  chat → calls Agent Engine ──┼──remote──▶  apps/agent (Router)
                         └──────────────────────────────┘                     │ transfers to…
                                                            ┌──────────────┬───┴──────────────┬─────────────────┬───────────────┐
                                                            ▼              ▼                  ▼                 ▼               ▼
                                                       Ingestion      Clause-Extraction   Renewal-Watcher      Q&A          Title-Status
                                                       (Document AI)  (clauses + risk)    (date/SLA rules)  (Vertex Search) (post-sales)
```

| Component | Google product | Where |
|---|---|---|
| Multi-agent orchestration | **ADK**, deployed on **Agent Engine** | `contract_agent/`, `apps/agent/` |
| Document extraction | **Document AI** (Form Parser) | `contract_agent/tools/docai.py` |
| Grounded RAG Q&A | **Vertex AI Search** | `contract_agent/tools/search.py` |
| Rules-based alerting | Plain Python | `contract_agent/tools/alerts.py` |
| Web frontend | FastAPI + vanilla JS, deployable to **Vercel** | `apps/web/` |

The tools **degrade gracefully**: RAG falls back to local keyword search,
extraction reads seeded JSON, alerts are pure Python. So the console still
functions even before the cloud services are provisioned.

## Prerequisites

- Python 3.12 (`./.venv` already created)
- gcloud CLI, authenticated (`gcloud auth login` + `gcloud auth application-default login`)
- A billing-enabled GCP project with your account granted (see
  `apps/agent/scripts/grant_access.sh`): `aiplatform.user`,
  `discoveryengine.admin`, `documentai.editor`, `storage.admin`,
  `serviceusage.serviceUsageConsumer`, `iam.serviceAccountUser`.

## Setup

```bash
# 1. Install deps for both apps (once)
./.venv/bin/pip install -r requirements.txt

# 2. Generate synthetic contracts (PDF + JSON) — already done
./.venv/bin/python data/generate_contracts.py

# 3. Configure — copy .env.example to .env and fill in your project
```

## Run the demo locally

**Option A — ADK's built-in dev UI** (best for inspecting agent internals):

```bash
./.venv/bin/adk web        # then open the printed URL, pick "contract_agent"
```

**Option B — the three persona consoles**, calling the deployed Agent Engine:

```bash
cd apps/web && ../../.venv/bin/uvicorn server.app:app --port 8000
# open http://localhost:8000  → Legal / CSD / Buyer
```

## Provision the live cloud services (run from the repo root)

```bash
set -a; source .env; set +a
bash apps/agent/scripts/setup_gcp.sh                             # GCS bucket + upload + manifest
./.venv/bin/python apps/agent/scripts/create_docai_processor.py  # Document AI processor
./.venv/bin/python apps/agent/scripts/create_datastore.py        # Vertex AI Search data store
./.venv/bin/python apps/agent/scripts/deploy_agent_engine.py     # deploy the agent to Agent Engine
```

Each script writes the resulting IDs back into the repo-root `.env`.

Then register the deployed resource in the **Gemini Enterprise console**
(Agents → Add → Agent Engine) to expose it to employees.

## Deploying apps/web to Vercel

See `apps/web/README.md` — it needs the deployed agent's resource name and a
service-account key (since Vercel has no local `gcloud` session to fall back
on). `apps/agent/scripts/grant_service_account_access.sh` is the one-time IAM
grant that key needs from the project owner.
