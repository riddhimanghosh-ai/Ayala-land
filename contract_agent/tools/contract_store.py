"""
The demo's contract 'database'.

Right now it reads the ground-truth JSON produced by data/generate_contracts.py.
In Phase 3 the extraction step is backed by Document AI and the free-text search
by Vertex AI Search — but this module keeps a stable interface so the agents and
their tools never have to change.
"""

import json
from functools import lru_cache
from typing import Optional

from contract_agent.config import EXTRACTED_DIR


@lru_cache(maxsize=1)
def _load_all() -> dict:
    """Load every extracted contract JSON into an {id: record} map."""
    records = {}
    for path in sorted(EXTRACTED_DIR.glob("*.json")):
        if path.name.startswith("_"):
            continue
        with open(path) as f:
            rec = json.load(f)
        records[rec["id"]] = rec
    return records


def all_contracts() -> list[dict]:
    return list(_load_all().values())


def get_contract(contract_id: str) -> Optional[dict]:
    return _load_all().get(contract_id.strip().upper())


def find_by_counterparty(name: str) -> list[dict]:
    """Fuzzy-ish match on counterparty (buyer/vendor/tenant) name."""
    name = name.strip().lower()
    return [c for c in all_contracts() if name in c.get("counterparty", "").lower()]


def find_by_project(project: str) -> list[dict]:
    project = project.strip().lower()
    return [c for c in all_contracts() if project in (c.get("project") or "").lower()]
