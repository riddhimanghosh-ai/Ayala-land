"""Title-Status sub-agent: post-sales title, turnover & amortization tracking."""

from google.adk.agents import LlmAgent

from contract_agent.config import GEMINI_MODEL
from contract_agent.prompts import TITLE_INSTRUCTION
from contract_agent.tools.titles import find_buyer_contracts, get_title_status

title_agent = LlmAgent(
    name="title_agent",
    model=GEMINI_MODEL,
    description=(
        "Handles post-sales buyer questions: title-transfer stage, unit "
        "turnover, and amortization status for a Contract to Sell. Powers the "
        "buyer portal and Amicassa CSD console."
    ),
    instruction=TITLE_INSTRUCTION,
    tools=[get_title_status, find_buyer_contracts],
)
