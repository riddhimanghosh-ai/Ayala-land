"""Clause-Extraction sub-agent: what a contract says + its risks."""

from google.adk.agents import LlmAgent

from contract_agent.config import GEMINI_MODEL
from contract_agent.prompts import CLAUSE_INSTRUCTION
from contract_agent.tools.clauses import assess_risk, get_clauses

clause_agent = LlmAgent(
    name="clause_agent",
    model=GEMINI_MODEL,
    description=(
        "Answers questions about the specific clauses of a single contract "
        "(liability, renewal, termination, penalties) and assesses its risks."
    ),
    instruction=CLAUSE_INSTRUCTION,
    tools=[get_clauses, assess_risk],
)
