"""
Thin dispatcher that knows how to invoke an "agent under test", regardless of
whether it's a live HTTP endpoint or a local Python function registered in
local_agents.py (useful for testing your own in-process projects like the
PR Reviewer without standing up a server).
"""
import time

import httpx

from app.config import get_settings
from app.models import Agent, AgentType
from app.services import local_agents

settings = get_settings()


class AgentInvocationResult:
    def __init__(self, output: str | None, error: str | None, latency_ms: int):
        self.output = output
        self.error = error
        self.latency_ms = latency_ms


async def invoke_agent(agent: Agent, prompt: str) -> AgentInvocationResult:
    start = time.perf_counter()
    try:
        if agent.agent_type == AgentType.http_endpoint:
            output = await _invoke_http(agent.endpoint_url, prompt)
        elif agent.agent_type == AgentType.local_function:
            output = await local_agents.invoke(agent.function_ref, prompt)
        else:
            raise ValueError(f"Unknown agent_type: {agent.agent_type}")
        latency_ms = int((time.perf_counter() - start) * 1000)
        return AgentInvocationResult(output=output, error=None, latency_ms=latency_ms)
    except Exception as exc:  # noqa: BLE001 - we want to capture and score any failure
        latency_ms = int((time.perf_counter() - start) * 1000)
        return AgentInvocationResult(output=None, error=str(exc), latency_ms=latency_ms)


async def _invoke_http(endpoint_url: str, prompt: str) -> str:
    """
    POSTs {"input": prompt} and expects either a raw string body or a JSON
    body with an "output"/"response"/"text" field. Adjust to match your
    agent's actual contract if it differs.
    """
    async with httpx.AsyncClient(timeout=settings.agent_http_timeout) as client:
        resp = await client.post(endpoint_url, json={"input": prompt})
        resp.raise_for_status()
        content_type = resp.headers.get("content-type", "")
        if "application/json" in content_type:
            data = resp.json()
            if isinstance(data, str):
                return data
            for key in ("output", "response", "text", "result"):
                if key in data:
                    return str(data[key])
            return str(data)
        return resp.text
