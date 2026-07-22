"""
Quick end-to-end check: run a few prompts through the real agent + Runner.
Run from the repo root: ./.venv/bin/python apps/agent/scripts/smoke_test.py
"""

import asyncio
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from contract_agent.agent import root_agent

APP = "smoke"


async def ask(runner, user, sid, text):
    await runner.session_service.create_session(app_name=APP, user_id=user, session_id=sid)
    content = types.Content(role="user", parts=[types.Part(text=text)])
    final, agents, tools = "", [], []
    async for ev in runner.run_async(user_id=user, session_id=sid, new_message=content):
        a = getattr(ev, "author", None)
        if a and a not in agents and a != "user":
            agents.append(a)
        if ev.content and ev.content.parts:
            for p in ev.content.parts:
                if getattr(p, "function_call", None):
                    tools.append(p.function_call.name)
                elif getattr(p, "text", None) and ev.is_final_response():
                    final += p.text
    return final.strip(), agents, tools


async def main():
    runner = Runner(app_name=APP, agent=root_agent, session_service=InMemorySessionService())
    prompts = [
        ("legal", "Which renewal notice deadlines have we missed, and what should we do?"),
        ("legal", "What are the liquidated-damages terms across our construction contracts?"),
        ("buyer", "[Buyer on CTS-2023-0417] Where is my title right now?"),
    ]
    for i, (persona, q) in enumerate(prompts):
        print(f"\n{'='*70}\n[{persona}] Q: {q}\n{'-'*70}")
        answer, agents, tools = await ask(runner, f"u{i}", f"s{i}", q)
        print(f"Agents: {agents}")
        print(f"Tools : {tools}")
        print(f"Answer:\n{answer}")


if __name__ == "__main__":
    asyncio.run(main())
