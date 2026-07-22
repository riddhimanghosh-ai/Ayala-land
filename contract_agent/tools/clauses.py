"""Tools for the Clause-Extraction agent."""

from contract_agent.tools.contract_store import get_contract


def get_clauses(contract_id: str) -> dict:
    """Return the material clauses of a contract with their full text.

    Use this when the user asks what a contract says about a topic (liability,
    renewal, termination, penalties, retention, etc.) or wants the clauses of a
    specific contract listed.

    Args:
        contract_id: The contract reference, e.g. 'CON-2024-0012'.
    """
    c = get_contract(contract_id)
    if not c:
        return {"error": f"No contract found with id '{contract_id}'."}
    pages = c.get("key_clause_pages", [])
    return {
        "id": c["id"],
        "title": c["title"],
        "governing_law": c.get("governing_law"),
        "clauses": [
            {"heading": h, "text": t, "page": pages[i] if i < len(pages) else None}
            for i, (h, t) in enumerate(c.get("key_clauses", []))
        ],
    }


def assess_risk(contract_id: str) -> dict:
    """Return the identified risk flags and their severity for a contract.

    Use this when the user asks about risk, exposure, penalties, or 'what should
    I worry about' on a specific contract.

    Args:
        contract_id: The contract reference, e.g. 'VSA-2024-0071'.
    """
    c = get_contract(contract_id)
    if not c:
        return {"error": f"No contract found with id '{contract_id}'."}
    flags = c.get("risk_flags", [])

    def severity(flag: str) -> str:
        f = flag.lower()
        if any(k in f for k in ("expired", "passed", "breach", "arrears", "without")):
            return "HIGH"
        if any(k in f for k in ("delay", "exposure", "outstanding", "risk")):
            return "MEDIUM"
        return "LOW"

    return {
        "id": c["id"],
        "title": c["title"],
        "risk_count": len(flags),
        "risks": [{"flag": f, "severity": severity(f)} for f in flags],
    }
