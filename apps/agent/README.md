# apps/agent — the ADK Router + 5 sub-agents

The AI reasoning layer: a Router agent that delegates to Ingestion,
Clause-Extraction, Renewal-Watcher, Q&A, and Title-Status sub-agents. Built
with the Agent Development Kit, deployed to **Vertex AI Agent Engine** (a
managed, autoscaling runtime) — this is what makes the agent "hosted on
Gemini Enterprise" rather than tied to anyone's laptop.

This app is **not** deployed to Vercel. It's deployed to Google Cloud, once,
whenever the agent logic changes. `apps/web` calls the deployed resource
remotely — it never runs this agent in-process.

The actual agent source (`contract_agent/`) lives at the repo root, shared
with `apps/web` (which only imports the ADK-free `contract_agent.tools.*`
and `contract_agent.config` — never `contract_agent.agent`, so it never pulls
in `google-adk`).

## Local dev

```bash
# from the repo root
./.venv/bin/adk web        # ADK's built-in dev UI — inspect agent internals
```

## Provisioning & deployment (run from the repo root)

```bash
bash apps/agent/scripts/setup_gcp.sh                        # GCS bucket + upload contracts
./.venv/bin/python apps/agent/scripts/create_docai_processor.py   # Document AI processor
./.venv/bin/python apps/agent/scripts/create_datastore.py         # Vertex AI Search data store
./.venv/bin/python apps/agent/scripts/deploy_agent_engine.py       # deploy to Agent Engine
```

Each script writes the IDs it creates back into the repo-root `.env`. Redeploy
whenever `contract_agent/` changes — `apps/web` picks up the new resource the
next time it's restarted (it reads `AGENT_ENGINE_RESOURCE_NAME` from `.env` /
its host's environment variables).

`apps/agent/scripts/smoke_test.py` is a quick end-to-end sanity check that
runs a few prompts through the agent directly (bypassing the web server).
