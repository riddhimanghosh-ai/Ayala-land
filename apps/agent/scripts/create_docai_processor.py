"""
Phase 3, step 2 — create the Document AI Contract processor.

Document AI has a pre-trained CONTRACT_PROCESSOR that extracts contract entities
(parties, effective/expiry dates, renewal terms, payment terms, ...) from PDFs
with no training. This creates one and appends its id to .env as
DOCAI_PROCESSOR_ID, which contract_agent/tools/extraction.py will use.

Run from the repo root after access is granted:
    ./.venv/bin/python apps/agent/scripts/create_docai_processor.py
"""

import os
from pathlib import Path

from google.api_core.client_options import ClientOptions
from google.cloud import documentai

PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "yash-test-495112")
LOCATION = os.getenv("DOCAI_LOCATION", "us")  # Document AI uses 'us' or 'eu'
DISPLAY_NAME = "ayala-contract-parser"
# The specialized CONTRACT_PROCESSOR is no longer GA; FORM_PARSER extracts the
# key-value pairs + tables from each contract's "Key Terms" section.
PROCESSOR_TYPE = "FORM_PARSER_PROCESSOR"


def main():
    opts = ClientOptions(api_endpoint=f"{LOCATION}-documentai.googleapis.com")
    client = documentai.DocumentProcessorServiceClient(client_options=opts)
    parent = client.common_location_path(PROJECT, LOCATION)

    # Reuse an existing processor with our display name if present.
    for p in client.list_processors(parent=parent):
        if p.display_name == DISPLAY_NAME:
            print(f"Reusing existing processor: {p.name}")
            _write_env(p.name.split("/")[-1])
            return

    processor = client.create_processor(
        parent=parent,
        processor=documentai.Processor(
            display_name=DISPLAY_NAME, type_=PROCESSOR_TYPE
        ),
    )
    processor_id = processor.name.split("/")[-1]
    print(f"Created {PROCESSOR_TYPE}: {processor.name}")
    _write_env(processor_id)


def _write_env(processor_id: str):
    env_path = Path(__file__).resolve().parents[3] / ".env"  # repo root
    lines = env_path.read_text().splitlines() if env_path.exists() else []
    out, seen = [], False
    for ln in lines:
        if ln.startswith("DOCAI_PROCESSOR_ID="):
            out.append(f"DOCAI_PROCESSOR_ID={processor_id}")
            seen = True
        else:
            out.append(ln)
    if not seen:
        out.append(f"DOCAI_PROCESSOR_ID={processor_id}")
    env_path.write_text("\n".join(out) + "\n")
    print(f"Wrote DOCAI_PROCESSOR_ID={processor_id} to {env_path}")


if __name__ == "__main__":
    main()
