"""
Root agent = the Router.

It owns no contract tools itself. Instead it holds the five specialists as
`sub_agents`; the Gemini model reads each specialist's `description` and
transfers the conversation to whichever one fits the request. This is ADK's
native multi-agent orchestration — the 'Router dispatching to 5 sub-agents'.

ADK discovers this module and uses the variable named `root_agent`.
"""

from google.adk.agents import LlmAgent

from contract_agent.config import GEMINI_MODEL
from contract_agent.prompts import ROUTER_INSTRUCTION
from contract_agent.sub_agents import (
    clause_agent,
    ingestion_agent,
    qa_agent,
    renewal_agent,
    title_agent,
)

root_agent = LlmAgent(
    name="contract_router",
    model=GEMINI_MODEL,
    description="Ayala Land Contract & Legal Intelligence router.",
    instruction=ROUTER_INSTRUCTION,
    sub_agents=[
        ingestion_agent,
        clause_agent,
        renewal_agent,
        qa_agent,
        title_agent,
    ],
)
