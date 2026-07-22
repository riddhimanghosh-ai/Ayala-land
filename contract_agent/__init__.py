# Deliberately empty. `contract_agent.tools` and `contract_agent.config` are
# pure Python with no ADK dependency, used directly by apps/web. `agent.py`
# (which pulls in google-adk) is imported explicitly only by apps/agent's
# deploy tooling and `adk web` — never implicitly via this package init.
