# apps/web — the 3 persona consoles

FastAPI server + the Legal, Amicassa CSD, and Buyer frontends. This is the
**Vercel-deployable** surface of the project.

Deliberately has **no `google-adk` dependency** — it calls the already-deployed
Agent Engine resource (see `apps/agent/`) remotely for chat, and hits the
pure-Python tools in `contract_agent/tools/` directly (no LLM involved) for
the Portfolio, Alerts, and Ingestion data screens. That split keeps this app
light — important for serverless cold starts.

## Local dev

```bash
# from the repo root, with the shared .venv active and .env populated
cd apps/web
../../.venv/bin/uvicorn server.app:app --reload --port 8000
```

Open `http://localhost:8000` — `/legal`, `/csd`, `/buyer`.

## Deploying to Vercel

This app reads `contract_agent/` and `data/` from the repo root (two levels
up) — `vercel.json` bundles those via `includeFiles`. Set these environment
variables in the Vercel project:

| Variable | Where it comes from |
|---|---|
| `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION` | your GCP project |
| `AGENT_ENGINE_RESOURCE_NAME` | printed by `apps/agent/scripts/deploy_agent_engine.py` |
| `DOCAI_PROCESSOR_ID`, `DOCAI_LOCATION` | printed by `apps/agent/scripts/create_docai_processor.py` |
| `VERTEX_SEARCH_DATASTORE_ID`, `VERTEX_SEARCH_ENGINE_ID`, `VERTEX_SEARCH_LOCATION` | printed by `apps/agent/scripts/create_datastore.py` |
| `GEMINI_MODEL`, `DEMO_TODAY` | copy from `.env` |
| `GOOGLE_APPLICATION_CREDENTIALS_JSON` | the **full JSON contents** of the `ayala-web-console` service account key — Vercel has no local ADC file to fall back on. See `apps/agent/scripts/grant_service_account_access.sh` for the one-time IAM grant that service account needs (ask the project owner to run it). |

Local dev never needs `GOOGLE_APPLICATION_CREDENTIALS_JSON` — it uses your
`gcloud auth application-default login` session instead (see
`contract_agent/gcp_auth.py` for the fallback logic).

Vercel's exact Python-monorepo bundling flags may need a small adjustment the
first time you deploy — `vercel.json` here is a standard starting point, not
a verified-on-Vercel config.
