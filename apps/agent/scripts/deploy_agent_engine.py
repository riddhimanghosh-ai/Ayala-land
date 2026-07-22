"""
Phase 5 — deploy the router agent to Vertex AI Agent Engine (managed runtime).

Agent Engine hosts the ADK agent as a scalable, serverless endpoint with managed
sessions — the production home for a Gemini Enterprise agent. After deploy, the
returned resource name can be registered in the Gemini Enterprise console so it
appears to employees alongside Google's built-in agents.

Prereqs: access granted, .env populated, a staging bucket.
Run from the repo root:  ./.venv/bin/python apps/agent/scripts/deploy_agent_engine.py
"""

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import vertexai
from vertexai import agent_engines
from vertexai.preview import reasoning_engines

from contract_agent.agent import root_agent

PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "yash-test-495112")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
STAGING_BUCKET = os.getenv("GCS_BUCKET") or f"gs://{PROJECT}-ayala-contracts"

# The hosted container is a clean environment — it does NOT read your local
# .env file. Whatever contract_agent/config.py needs at runtime (Document AI
# processor id, Vertex AI Search data store/engine ids, model, ...) must be
# passed explicitly here so the deployed agent has full parity with the local
# demo (live Document AI + live Vertex AI Search, not fallbacks).
# NOTE: GOOGLE_CLOUD_PROJECT / GOOGLE_CLOUD_LOCATION are RESERVED — Agent
# Engine injects them itself; declaring them here fails deployment.
ENV_VARS = {
    "GOOGLE_GENAI_USE_VERTEXAI": os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "TRUE"),
    "GEMINI_MODEL": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    "DOCAI_LOCATION": os.getenv("DOCAI_LOCATION", "us"),
    "DOCAI_PROCESSOR_ID": os.getenv("DOCAI_PROCESSOR_ID", ""),
    "VERTEX_SEARCH_LOCATION": os.getenv("VERTEX_SEARCH_LOCATION", "global"),
    "VERTEX_SEARCH_DATASTORE_ID": os.getenv("VERTEX_SEARCH_DATASTORE_ID", ""),
    "VERTEX_SEARCH_ENGINE_ID": os.getenv("VERTEX_SEARCH_ENGINE_ID", ""),
    "GCS_BUCKET": STAGING_BUCKET,
    "DEMO_TODAY": os.getenv("DEMO_TODAY", "2026-07-22"),
}


def main():
    vertexai.init(project=PROJECT, location=LOCATION, staging_bucket=STAGING_BUCKET)

    missing = [k for k in ("DOCAI_PROCESSOR_ID", "VERTEX_SEARCH_DATASTORE_ID",
                           "VERTEX_SEARCH_ENGINE_ID") if not ENV_VARS[k]]
    if missing:
        print(f"!! Warning: {missing} are empty in your .env — the hosted agent "
              f"will fall back to local search / pre-extracted fields for those.")

    # Wrap the ADK agent for Agent Engine.
    app = reasoning_engines.AdkApp(agent=root_agent, enable_tracing=True)

    print(f">> Deploying '{root_agent.name}' to Agent Engine in {LOCATION}...")
    print("   (packages the contract_agent module + data; takes several minutes)")
    remote_app = agent_engines.create(
        agent_engine=app,
        display_name="Ayala Land Contract & Legal Agent",
        description="Router + 5 specialist sub-agents for contract intelligence.",
        requirements=[
            "google-cloud-aiplatform[agent_engines]>=1.60.0",  # provides the vertexai runtime
            "google-adk>=1.0.0",
            "google-cloud-documentai>=2.20.0",
            "google-cloud-discoveryengine>=0.11.0",
            "python-dotenv>=1.0.0",
        ],
        # NOTE: must be relative paths (from CWD, i.e. the repo root) — an
        # absolute path here makes Agent Engine bundle the *full* directory
        # structure inside the deployed container instead of just
        # "contract_agent" at the archive root, breaking `import contract_agent`
        # at runtime (confirmed via a failed asia-southeast1 deploy).
        extra_packages=["contract_agent", "data/extracted", "data/contracts"],
        env_vars=ENV_VARS,
    )

    print("\n>> Deployed. Resource name:")
    print(f"   {remote_app.resource_name}")
    print("\nRegister this resource in the Gemini Enterprise console "
          "(Agents → Add → Agent Engine) to expose it to employees.")


if __name__ == "__main__":
    main()
