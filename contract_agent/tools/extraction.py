"""
Tools for the Ingestion agent.

extract_contract() is the seam where Document AI plugs in (Phase 3). Today it
returns the pre-extracted structured record; once DOCAI_PROCESSOR_ID is set it
will run the PDF through Document AI's Contract parser and normalize the result.
"""

from contract_agent.tools.contract_store import all_contracts, get_contract


def list_contracts() -> dict:
    """List every contract currently in the repository.

    Use this to give the user an inventory or to help them pick a contract to
    inspect. Returns id, type, title, the Ayala Land entity, counterparty, and
    project for each contract.
    """
    items = [
        {
            "id": c["id"],
            "type": c["type"],
            "title": c["title"],
            "ayala_entity": c["ayala_entity"],
            "counterparty": c["counterparty"],
            "project": c.get("project"),
        }
        for c in all_contracts()
    ]
    return {"count": len(items), "contracts": items}


def extract_contract(contract_id: str) -> dict:
    """Extract the full structured field set from a single contract document.

    This is the multimodal ingestion step: it parses the source contract and
    returns normalized fields — parties, dates, price, payment terms, renewal
    terms, SLA, title status, and material clauses.

    Args:
        contract_id: The contract reference, e.g. 'VSA-2024-0071'.

    Returns:
        The structured contract record, or an error if the id is unknown.
    """
    c = get_contract(contract_id)
    if not c:
        return {"error": f"No contract found with id '{contract_id}'."}
    return {
        "id": c["id"],
        "type": c["type"],
        "title": c["title"],
        "ayala_entity": c["ayala_entity"],
        "counterparty": c["counterparty"],
        "counterparty_role": c.get("counterparty_role"),
        "project": c.get("project"),
        "unit": c.get("unit"),
        "effective_date": c.get("effective_date"),
        "expiry_date": c.get("expiry_date"),
        "total_contract_price": c.get("total_contract_price"),
        "payment_terms": c.get("payment_terms"),
        "renewal_terms": c.get("renewal_terms"),
        "notice_deadline": c.get("notice_deadline"),
        "sla": c.get("sla"),
        "sla_status": c.get("sla_status"),
        "governing_law": c.get("governing_law"),
        # Post-sale / title fields — present on Contracts to Sell.
        "amortization_monthly": c.get("amortization_monthly"),
        "amortization_status": c.get("amortization_status"),
        "next_payment_due": c.get("next_payment_due"),
        "turnover_status": c.get("turnover_status"),
        "title_status": c.get("title_status"),
        "tct_number": c.get("tct_number"),
        "title_transfer_stage": c.get("title_transfer_stage"),
        "num_clauses": len(c.get("key_clauses", [])),
        "risk_flags": c.get("risk_flags", []),
    }
