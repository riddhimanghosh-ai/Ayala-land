"""
Live Document AI extraction, used by the Ingestion agent's
`parse_with_document_ai` tool. Only active once DOCAI_PROCESSOR_ID is set
(after scripts/create_docai_processor.py runs); otherwise the agent uses the
pre-extracted fields instead.
"""

from contract_agent import config
from contract_agent.tools.contract_store import get_contract


def parse_with_document_ai(contract_id: str) -> dict:
    """Run a contract's source PDF through Document AI and return raw entities.

    Use this to demonstrate live multimodal extraction from the scanned/PDF
    document (parties, dates, clauses) rather than pre-parsed data. Requires the
    Document AI processor to be configured.

    Args:
        contract_id: The contract reference, e.g. 'CON-2024-0012'.
    """
    c = get_contract(contract_id)
    if not c:
        return {"error": f"No contract found with id '{contract_id}'."}

    if not config.DOCAI_PROCESSOR_ID:
        return {
            "status": "document_ai_not_configured",
            "note": ("Document AI processor not set up yet. Run "
                     "scripts/create_docai_processor.py, then retry. "
                     "Falling back to pre-extracted fields."),
            "pre_extracted": {
                "parties": [c["ayala_entity"], c["counterparty"]],
                "effective_date": c.get("effective_date"),
                "expiry_date": c.get("expiry_date"),
                "total_contract_price": c.get("total_contract_price"),
            },
        }

    from google.api_core.client_options import ClientOptions
    from google.cloud import documentai

    pdf_path = config.CONTRACTS_PDF_DIR / f"{contract_id}.pdf"
    if not pdf_path.exists():
        return {"error": f"Source PDF not found for {contract_id}."}

    from contract_agent.gcp_auth import get_credentials

    opts = ClientOptions(api_endpoint=f"{config.DOCAI_LOCATION}-documentai.googleapis.com")
    client = documentai.DocumentProcessorServiceClient(
        client_options=opts, credentials=get_credentials()
    )
    name = client.processor_path(
        config.GOOGLE_CLOUD_PROJECT, config.DOCAI_LOCATION, config.DOCAI_PROCESSOR_ID
    )
    with open(pdf_path, "rb") as f:
        raw = f.read()
    result = client.process_document(
        request=documentai.ProcessRequest(
            name=name,
            raw_document=documentai.RawDocument(content=raw, mime_type="application/pdf"),
        )
    )
    doc = result.document

    def text_of(layout) -> str:
        """Resolve a layout's text anchor back to the document text."""
        if not layout or not layout.text_anchor.text_segments:
            return ""
        parts = []
        for seg in layout.text_anchor.text_segments:
            parts.append(doc.text[int(seg.start_index):int(seg.end_index)])
        return " ".join(parts).strip().replace("\n", " ")

    fields = []
    for page in doc.pages:
        for ff in page.form_fields:
            fields.append({
                "field": text_of(ff.field_name),
                "value": text_of(ff.field_value),
                "confidence": round(ff.field_value.confidence, 3),
            })
    return {
        "status": "extracted_by_document_ai",
        "processor": "FORM_PARSER_PROCESSOR",
        "contract_id": contract_id,
        "page_count": len(doc.pages),
        "field_count": len(fields),
        "fields": fields[:40],
    }
