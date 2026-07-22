"""
Tools for the Q&A agent — grounded, cited retrieval across the repository.

When VERTEX_SEARCH_DATASTORE_ID is configured (Phase 3) this queries a Vertex AI
Search data store and returns its extractive answers + citations. Until then it
falls back to a local keyword search over the extracted JSON so the Q&A flow is
demoable immediately. Either way the return shape is the same: an answer-ready
list of snippets, each tagged with its source contract id (the citation).
"""

import json

from contract_agent import config
from contract_agent.tools.contract_store import all_contracts


_STOPWORDS = {
    "the", "and", "for", "our", "are", "what", "which", "with", "across",
    "about", "does", "that", "this", "have", "has", "their", "them", "from",
    "into", "terms", "term", "contract", "contracts", "any", "all",
}


def _local_search(query: str, top_k: int) -> list[dict]:
    # Normalize: hyphens -> spaces, drop stopwords + short tokens.
    norm = query.lower().replace("-", " ").replace("/", " ")
    terms = [t for t in norm.split() if len(t) > 2 and t not in _STOPWORDS]
    scored = []
    for c in all_contracts():
        blob = json.dumps(c).lower()
        score = sum(blob.count(t) for t in terms)
        if score:
            scored.append((score, c))
    scored.sort(key=lambda x: -x[0])
    results = []
    for score, c in scored[:top_k]:
        results.append({
            "contract_id": c["id"],
            "title": c["title"],
            "counterparty": c["counterparty"],
            "snippet": _snippet_for(c, terms),
            "relevance": score,
        })
    return results


def _snippet_for(c: dict, terms: list[str]) -> str:
    # Prefer a clause or field that mentions a query term.
    candidates = []
    for h, t in c.get("key_clauses", []):
        candidates.append(f"{h}: {t}")
    for k in ("payment_terms", "renewal_terms", "sla", "sla_status",
              "title_status", "amortization_status", "governing_law"):
        if c.get(k):
            candidates.append(f"{k}: {c[k]}")
    for cand in candidates:
        if any(t in cand.lower() for t in terms):
            return cand
    return candidates[0] if candidates else c.get("title", "")


def _vertex_search(query: str, top_k: int) -> list[dict]:
    from google.cloud import discoveryengine_v1 as de

    from contract_agent.gcp_auth import get_credentials

    client = de.SearchServiceClient(credentials=get_credentials())
    serving_config = (
        f"projects/{config.GOOGLE_CLOUD_PROJECT}/locations/{config.VERTEX_SEARCH_LOCATION}"
        f"/collections/default_collection/engines/{config.VERTEX_SEARCH_ENGINE_ID}"
        f"/servingConfigs/default_serving_config"
    )
    req = de.SearchRequest(
        serving_config=serving_config,
        query=query,
        page_size=top_k,
        content_search_spec=de.SearchRequest.ContentSearchSpec(
            extractive_content_spec=de.SearchRequest.ContentSearchSpec.ExtractiveContentSpec(
                max_extractive_answer_count=1,
            ),
        ),
    )
    results = []
    for r in client.search(req).results:
        doc = r.document
        data = dict(doc.derived_struct_data) if doc.derived_struct_data else {}
        answers = data.get("extractive_answers", [{}])
        snippet = answers[0].get("content", "") if answers else ""
        results.append({
            "contract_id": doc.id,
            "title": data.get("title", doc.id),
            "snippet": snippet,
            "relevance": None,
        })
    return results


def search_contracts(query: str, top_k: int = 5) -> dict:
    """Search the full contract repository for passages relevant to a question.

    Use this to answer any natural-language question about contract contents
    across the whole portfolio (not a single known contract). Always cite the
    returned `contract_id`s in your answer so the user can trace every claim.

    Args:
        query: The user's question or search phrase.
        top_k: Max passages to return (default 5).
    """
    backend = "vertex_ai_search" if config.VERTEX_SEARCH_ENGINE_ID else "local_keyword"
    try:
        results = (_vertex_search(query, top_k) if config.VERTEX_SEARCH_ENGINE_ID
                   else _local_search(query, top_k))
    except Exception as e:  # keep the demo resilient if the data store isn't ready
        results = _local_search(query, top_k)
        backend = f"local_keyword (fallback: {type(e).__name__})"
    return {"backend": backend, "query": query, "count": len(results), "results": results}
