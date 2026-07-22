"""Q&A sub-agent: grounded, cited retrieval across the whole repository."""

from google.adk.agents import LlmAgent

from contract_agent.config import GEMINI_MODEL
from contract_agent.prompts import QA_INSTRUCTION
from contract_agent.tools.search import search_contracts

qa_agent = LlmAgent(
    name="qa_agent",
    model=GEMINI_MODEL,
    description=(
        "Answers open natural-language questions searched across the entire "
        "contract repository, with citations to source contract ids."
    ),
    instruction=QA_INSTRUCTION,
    tools=[search_contracts],
)
