const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  listAgents: () => request("/agents"),
  getAgent: (id) => request(`/agents/${id}`),
  createAgent: (payload) => request("/agents", { method: "POST", body: JSON.stringify(payload) }),
  deleteAgent: (id) => request(`/agents/${id}`, { method: "DELETE" }),

  listSuites: (agentId) => request(`/suites${agentId ? `?agent_id=${agentId}` : ""}`),
  getSuite: (id) => request(`/suites/${id}`),
  generateSuite: (payload) => request("/suites/generate", { method: "POST", body: JSON.stringify(payload) }),

  listRuns: (agentId) => request(`/runs${agentId ? `?agent_id=${agentId}` : ""}`),
  getRun: (id) => request(`/runs/${id}`),
  createRun: (payload) => request("/runs", { method: "POST", body: JSON.stringify(payload) }),
  diffRuns: (runId, baselineRunId) => request(`/runs/${runId}/diff/${baselineRunId}`),
};
