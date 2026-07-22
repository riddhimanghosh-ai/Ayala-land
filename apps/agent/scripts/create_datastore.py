"""
Phase 3, step 3 — create the Vertex AI Search data store + engine and import
the contract PDFs for grounded RAG.

Flow:
  1. Create a GENERIC, unstructured data store in the 'global' collection.
  2. Create a search engine (app) bound to it.
  3. Import documents from the GCS metadata manifest (data/search_manifest.jsonl),
     so each PDF is indexed under its contract id.
  4. Write VERTEX_SEARCH_DATASTORE_ID / VERTEX_SEARCH_ENGINE_ID to .env.

Run from the repo root after apps/agent/scripts/setup_gcp.sh has uploaded the manifest:
    ./.venv/bin/python apps/agent/scripts/create_datastore.py
"""

import os
import time
from pathlib import Path

from google.api_core.client_options import ClientOptions
from google.api_core.exceptions import AlreadyExists
from google.cloud import discoveryengine_v1 as de

PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "yash-test-495112")
LOCATION = os.getenv("VERTEX_SEARCH_LOCATION", "global")
BUCKET = os.getenv("GCS_BUCKET", f"gs://{PROJECT}-ayala-contracts")
DATASTORE_ID = "ayala-contracts-ds"
ENGINE_ID = "ayala-contracts-engine"

_API = f"{LOCATION}-discoveryengine.googleapis.com" if LOCATION != "global" else None
_OPTS = ClientOptions(api_endpoint=_API) if _API else None


def _collection_path() -> str:
    return f"projects/{PROJECT}/locations/{LOCATION}/collections/default_collection"


def create_data_store():
    client = de.DataStoreServiceClient(client_options=_OPTS)
    ds = de.DataStore(
        display_name="Ayala Land Contracts",
        industry_vertical=de.IndustryVertical.GENERIC,
        solution_types=[de.SolutionType.SOLUTION_TYPE_SEARCH],
        content_config=de.DataStore.ContentConfig.CONTENT_REQUIRED,
    )
    try:
        op = client.create_data_store(
            parent=_collection_path(), data_store=ds, data_store_id=DATASTORE_ID
        )
        op.result(timeout=300)
        print(f"Created data store: {DATASTORE_ID}")
    except AlreadyExists:
        print(f"Data store {DATASTORE_ID} already exists")


def import_documents():
    client = de.DocumentServiceClient(client_options=_OPTS)
    parent = (f"{_collection_path()}/dataStores/{DATASTORE_ID}"
              f"/branches/default_branch")
    op = client.import_documents(
        request=de.ImportDocumentsRequest(
            parent=parent,
            gcs_source=de.GcsSource(
                input_uris=[f"{BUCKET}/search_manifest.jsonl"],
                data_schema="document",
            ),
            reconciliation_mode=de.ImportDocumentsRequest.ReconciliationMode.INCREMENTAL,
        )
    )
    print("Importing documents (this indexes the PDFs; can take a few minutes)...")
    op.result(timeout=600)
    print("Import complete.")


def create_engine():
    client = de.EngineServiceClient(client_options=_OPTS)
    engine = de.Engine(
        display_name="Ayala Contracts Search",
        solution_type=de.SolutionType.SOLUTION_TYPE_SEARCH,
        industry_vertical=de.IndustryVertical.GENERIC,
        data_store_ids=[DATASTORE_ID],
        search_engine_config=de.Engine.SearchEngineConfig(
            search_tier=de.SearchTier.SEARCH_TIER_ENTERPRISE,
            search_add_ons=[de.SearchAddOn.SEARCH_ADD_ON_LLM],
        ),
    )
    try:
        op = client.create_engine(
            parent=_collection_path(), engine=engine, engine_id=ENGINE_ID
        )
        op.result(timeout=300)
        print(f"Created engine: {ENGINE_ID}")
    except AlreadyExists:
        print(f"Engine {ENGINE_ID} already exists")


def write_env():
    env_path = Path(__file__).resolve().parents[3] / ".env"  # repo root
    updates = {
        "VERTEX_SEARCH_DATASTORE_ID": DATASTORE_ID,
        "VERTEX_SEARCH_ENGINE_ID": ENGINE_ID,
        "VERTEX_SEARCH_LOCATION": LOCATION,
    }
    lines = env_path.read_text().splitlines() if env_path.exists() else []
    for key, val in updates.items():
        for i, ln in enumerate(lines):
            if ln.startswith(f"{key}="):
                lines[i] = f"{key}={val}"
                break
        else:
            lines.append(f"{key}={val}")
    env_path.write_text("\n".join(lines) + "\n")
    print(f"Wrote Vertex AI Search IDs to {env_path}")


if __name__ == "__main__":
    create_data_store()
    time.sleep(5)
    import_documents()
    create_engine()
    write_env()
    print("\nVertex AI Search is ready. The Q&A agent will now use it automatically.")
