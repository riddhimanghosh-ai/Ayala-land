"""Renewal-Watcher sub-agent: expiries, notice deadlines, SLA breaches."""

from google.adk.agents import LlmAgent

from contract_agent.config import GEMINI_MODEL
from contract_agent.prompts import RENEWAL_INSTRUCTION
from contract_agent.tools.alerts import (
    check_renewal_deadlines,
    contracts_expiring_within,
    sla_breaches,
)

renewal_agent = LlmAgent(
    name="renewal_agent",
    model=GEMINI_MODEL,
    description=(
        "Monitors time-based risk: contracts expiring soon, renewal/notice "
        "deadlines (incl. silent auto-renewals), and SLA breaches. The "
        "proactive-alerts engine."
    ),
    instruction=RENEWAL_INSTRUCTION,
    tools=[contracts_expiring_within, check_renewal_deadlines, sla_breaches],
)
