import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api.js";
import ScoreTrendChart from "../components/ScoreTrendChart.jsx";

function NewAgentForm({ onCreated }) {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    name: "",
    description: "",
    agent_type: "http_endpoint",
    endpoint_url: "",
    function_ref: "",
  });
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const payload = {
        name: form.name,
        description: form.description || null,
        agent_type: form.agent_type,
        endpoint_url: form.agent_type === "http_endpoint" ? form.endpoint_url : null,
        function_ref: form.agent_type === "local_function" ? form.function_ref : null,
      };
      await api.createAgent(payload);
      setForm({ name: "", description: "", agent_type: "http_endpoint", endpoint_url: "", function_ref: "" });
      setOpen(false);
      onCreated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="panel px-4 py-2 text-sm font-medium text-mist-100 hover:border-phosphor/50 transition-colors"
      >
        + Register agent
      </button>
    );
  }

  return (
    <form onSubmit={submit} className="panel p-4 space-y-3 w-full max-w-md">
      <div className="eyebrow">Register agent under test</div>
      <input
        required
        placeholder="Agent name (e.g. pr-reviewer)"
        value={form.name}
        onChange={(e) => setForm({ ...form, name: e.target.value })}
        className="w-full bg-ink-800 border border-ink-600 rounded px-3 py-2 text-sm outline-none focus:border-phosphor/60"
      />
      <input
        placeholder="Description (optional)"
        value={form.description}
        onChange={(e) => setForm({ ...form, description: e.target.value })}
        className="w-full bg-ink-800 border border-ink-600 rounded px-3 py-2 text-sm outline-none focus:border-phosphor/60"
      />
      <div className="flex gap-2 text-sm">
        {["http_endpoint", "local_function"].map((t) => (
          <button
            type="button"
            key={t}
            onClick={() => setForm({ ...form, agent_type: t })}
            className={`px-3 py-1.5 rounded border ${
              form.agent_type === t
                ? "border-phosphor/50 text-phosphor bg-phosphor/10"
                : "border-ink-600 text-mist-400"
            }`}
          >
            {t === "http_endpoint" ? "HTTP endpoint" : "Local function"}
          </button>
        ))}
      </div>
      {form.agent_type === "http_endpoint" ? (
        <input
          required
          placeholder="https://your-agent.example.com/invoke"
          value={form.endpoint_url}
          onChange={(e) => setForm({ ...form, endpoint_url: e.target.value })}
          className="w-full bg-ink-800 border border-ink-600 rounded px-3 py-2 text-sm outline-none focus:border-phosphor/60 font-mono"
        />
      ) : (
        <input
          required
          placeholder="function_ref, e.g. pr_reviewer"
          value={form.function_ref}
          onChange={(e) => setForm({ ...form, function_ref: e.target.value })}
          className="w-full bg-ink-800 border border-ink-600 rounded px-3 py-2 text-sm outline-none focus:border-phosphor/60 font-mono"
        />
      )}
      {error && <div className="text-alarm text-xs">{error}</div>}
      <div className="flex gap-2">
        <button
          disabled={saving}
          className="bg-phosphor/90 hover:bg-phosphor text-ink-950 font-medium text-sm px-4 py-2 rounded disabled:opacity-50"
        >
          {saving ? "Saving…" : "Register"}
        </button>
        <button
          type="button"
          onClick={() => setOpen(false)}
          className="text-sm text-mist-400 px-3 py-2 hover:text-mist-100"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}

function AgentPanel({ agent, onChanged }) {
  const [suites, setSuites] = useState([]);
  const [runs, setRuns] = useState([]);
  const [expanded, setExpanded] = useState(false);
  const [taskDescription, setTaskDescription] = useState("");
  const [numCases, setNumCases] = useState(18);
  const [generating, setGenerating] = useState(false);
  const [genError, setGenError] = useState(null);
  const [selectedSuite, setSelectedSuite] = useState("");
  const [versionTag, setVersionTag] = useState("");
  const [baselineRunId, setBaselineRunId] = useState("");
  const [launching, setLaunching] = useState(false);
  const [launchError, setLaunchError] = useState(null);

  async function loadDetail() {
    const [s, r] = await Promise.all([api.listSuites(agent.id), api.listRuns(agent.id)]);
    setSuites(s);
    setRuns(r);
    if (s.length && !selectedSuite) setSelectedSuite(s[0].id);
  }

  useEffect(() => {
    if (expanded) loadDetail();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [expanded]);

  async function generateSuite(e) {
    e.preventDefault();
    setGenerating(true);
    setGenError(null);
    try {
      const suite = await api.generateSuite({ agent_id: agent.id, task_description: taskDescription, num_cases: Number(numCases) });
      setTaskDescription("");
      await loadDetail();
      setSelectedSuite(suite.id);
    } catch (err) {
      setGenError(err.message);
    } finally {
      setGenerating(false);
    }
  }

  async function launchRun(e) {
    e.preventDefault();
    setLaunching(true);
    setLaunchError(null);
    try {
      await api.createRun({
        agent_id: agent.id,
        suite_id: selectedSuite,
        version_tag: versionTag,
        baseline_run_id: baselineRunId || null,
      });
      setVersionTag("");
      await loadDetail();
      onChanged();
    } catch (err) {
      setLaunchError(err.message);
    } finally {
      setLaunching(false);
    }
  }

  const latest = agent.score_trend[agent.score_trend.length - 1];

  return (
    <div className="panel">
      <button
        onClick={() => setExpanded((v) => !v)}
        className="w-full flex items-center gap-4 p-4 text-left"
      >
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <span className="font-display font-medium text-mist-100">{agent.name}</span>
            <span className="eyebrow">{agent.agent_type === "http_endpoint" ? "http" : "local"}</span>
          </div>
          {agent.description && <div className="text-xs text-mist-400 mt-0.5">{agent.description}</div>}
        </div>
        <div className="w-40">
          <ScoreTrendChart trend={agent.score_trend} />
        </div>
        <div className="w-16 text-right score-readout text-lg text-mist-100">
          {latest?.mean_score != null ? latest.mean_score.toFixed(1) : "—"}
        </div>
        <span className="text-mist-400 text-xs">{expanded ? "▲" : "▼"}</span>
      </button>

      {expanded && (
        <div className="border-t border-ink-600 p-4 space-y-5">
          <div>
            <div className="eyebrow mb-2">Generate test suite</div>
            <form onSubmit={generateSuite} className="space-y-2">
              <textarea
                required
                placeholder="Describe the agent's task, e.g. 'Reviews GitHub pull requests and leaves inline comments on bugs, style issues, and missing tests.'"
                value={taskDescription}
                onChange={(e) => setTaskDescription(e.target.value)}
                rows={2}
                className="w-full bg-ink-800 border border-ink-600 rounded px-3 py-2 text-sm outline-none focus:border-phosphor/60"
              />
              <div className="flex items-center gap-2">
                <input
                  type="number"
                  min={5}
                  max={30}
                  value={numCases}
                  onChange={(e) => setNumCases(e.target.value)}
                  className="w-20 bg-ink-800 border border-ink-600 rounded px-2 py-1.5 text-sm font-mono"
                />
                <span className="text-xs text-mist-400">test cases</span>
                <button
                  disabled={generating}
                  className="ml-auto bg-ink-700 hover:bg-ink-600 border border-ink-600 text-sm px-3 py-1.5 rounded disabled:opacity-50"
                >
                  {generating ? "Generating…" : "Generate"}
                </button>
              </div>
              {genError && <div className="text-alarm text-xs">{genError}</div>}
            </form>
          </div>

          {suites.length > 0 && (
            <div>
              <div className="eyebrow mb-2">Launch run</div>
              <form onSubmit={launchRun} className="flex flex-wrap items-center gap-2">
                <select
                  value={selectedSuite}
                  onChange={(e) => setSelectedSuite(e.target.value)}
                  className="bg-ink-800 border border-ink-600 rounded px-2 py-1.5 text-sm"
                >
                  {suites.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.test_cases.length} cases — {s.task_description.slice(0, 40)}…
                    </option>
                  ))}
                </select>
                <input
                  required
                  placeholder="version tag, e.g. prompt-v3"
                  value={versionTag}
                  onChange={(e) => setVersionTag(e.target.value)}
                  className="bg-ink-800 border border-ink-600 rounded px-2 py-1.5 text-sm font-mono"
                />
                <select
                  value={baselineRunId}
                  onChange={(e) => setBaselineRunId(e.target.value)}
                  className="bg-ink-800 border border-ink-600 rounded px-2 py-1.5 text-sm"
                >
                  <option value="">no baseline</option>
                  {runs.map((r) => (
                    <option key={r.id} value={r.id}>
                      diff vs {r.version_tag}
                    </option>
                  ))}
                </select>
                <button
                  disabled={launching}
                  className="bg-phosphor/90 hover:bg-phosphor text-ink-950 font-medium text-sm px-3 py-1.5 rounded disabled:opacity-50"
                >
                  {launching ? "Starting…" : "Run eval"}
                </button>
              </form>
              {launchError && <div className="text-alarm text-xs mt-1">{launchError}</div>}
            </div>
          )}

          {runs.length > 0 && (
            <div>
              <div className="eyebrow mb-2">Runs</div>
              <div className="divide-y divide-ink-700">
                {runs.map((r) => (
                  <Link
                    key={r.id}
                    to={`/runs/${r.id}`}
                    className="flex items-center gap-3 py-2 text-sm hover:bg-ink-800/60 -mx-2 px-2 rounded"
                  >
                    <span className="font-mono text-mist-200">{r.version_tag}</span>
                    <span
                      className={`text-[10px] uppercase tracking-wide px-1.5 py-0.5 rounded border ${
                        r.status === "completed"
                          ? "border-phosphor/30 text-phosphor bg-phosphor/10"
                          : r.status === "failed"
                          ? "border-alarm/30 text-alarm bg-alarm/10"
                          : "border-amber/30 text-amber bg-amber/10"
                      }`}
                    >
                      {r.status}
                    </span>
                    {r.baseline_run_id && (
                      <span className="text-xs text-mist-400">↳ diff vs baseline</span>
                    )}
                    <span className="ml-auto score-readout text-mist-100">
                      {r.mean_score != null ? r.mean_score.toFixed(2) : "—"}
                    </span>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function Dashboard() {
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    const data = await api.listAgents();
    setAgents(data);
    setLoading(false);
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <div className="eyebrow mb-1">Observability</div>
          <h1 className="font-display text-2xl font-semibold text-mist-100">Agents under test</h1>
        </div>
        <NewAgentForm onCreated={load} />
      </div>

      {loading ? (
        <div className="text-mist-400 text-sm font-mono">loading…</div>
      ) : agents.length === 0 ? (
        <div className="panel p-8 text-center text-mist-400 text-sm">
          No agents registered yet. Register one to generate a test suite and run your first eval.
        </div>
      ) : (
        <div className="space-y-3">
          {agents.map((a) => (
            <AgentPanel key={a.id} agent={a} onChanged={load} />
          ))}
        </div>
      )}
    </div>
  );
}
