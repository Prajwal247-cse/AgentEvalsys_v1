"""
Registry for "local_function" agents — lets you eval your own in-process
projects (e.g. the Agentic PR Reviewer) without exposing an HTTP endpoint.

To wire up a real project:
  1. Import its callable here.
  2. Add an entry to REGISTRY mapping a stable string key -> async wrapper
     that takes a single `prompt: str` and returns `str`.
  3. Register an Agent with agent_type="local_function" and
     function_ref="<that key>".
"""
from typing import Awaitable, Callable

# Example wrapper for a hypothetical PR Reviewer agent. Replace the body with
# a real import + call into your project, e.g.:
#
#   from pr_reviewer.agent import run_review
#   async def pr_reviewer(prompt: str) -> str:
#       return await run_review(prompt)
#
async def _pr_reviewer_stub(prompt: str) -> str:
    raise NotImplementedError(
        "Wire this up to your Agentic PR Reviewer's entry point in "
        "app/services/local_agents.py, then reference it as "
        "function_ref='pr_reviewer'."
    )


REGISTRY: dict[str, Callable[[str], Awaitable[str]]] = {
    "pr_reviewer": _pr_reviewer_stub,
}


async def invoke(function_ref: str, prompt: str) -> str:
    if function_ref not in REGISTRY:
        raise ValueError(
            f"No local function registered for '{function_ref}'. "
            f"Known refs: {list(REGISTRY.keys())}"
        )
    return await REGISTRY[function_ref](prompt)
