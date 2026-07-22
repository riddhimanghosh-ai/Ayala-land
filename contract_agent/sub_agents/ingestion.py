"""Ingestion sub-agent: inventory + structured extraction of contracts."""

from google.adk.agents import LlmAgent

from contract_agent.config import GEMINI_MODEL
from contract_agent.prompts import INGESTION_INSTRUCTION
from contract_agent.tools.docai import parse_with_document_ai
from contract_agent.tools.extraction import extract_contract, list_contracts

ingestion_agent = LlmAgent(
    name="ingestion_agent",
    model=GEMINI_MODEL,
    description=(
        "Lists the contracts in the repository and extracts the structured "
        "field set (parties, dates, price, terms) from a specific contract. "
        "Can run live Document AI extraction on the source PDF."
    ),
    instruction=INGESTION_INSTRUCTION,
    tools=[list_contracts, extract_contract, parse_with_document_ai],
)
