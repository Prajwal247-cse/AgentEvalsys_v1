import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../lib/api.js";
import ScorePill from "../components/ScorePill.jsx";
import CategoryBadge from "../components/CategoryBadge.jsx";

function ResultRow({ result }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="border-b border-ink-700 last:border-b-0">
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center gap-3 py-2.5 text-left hover:bg-ink-800/50 -mx-2 px-2 rounded"
      >
        <span
          className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${
            result.passed ? "bg-phosphor" : result.passed === false ? "bg-alarm" : "bg-ink-600"
          }`}
        />
        <CategoryBadge category={result.category} />
        <span className="text-sm text-mist-200 truncate flex-1">{result.prompt}</span>
        {result.drift_flagged && (
          <span className="text-[10px] uppercase tracking-wide px-1.5 py-0.5 rounded border border-amber/30 text-amber bg-amber/10 flex-shrink-0">
            drift
          </span>
        )}
        <ScorePill score={result.overall_score} />
        <span className="text-mist-400 text-xs">{open ? "▲" : "▼"}</span>
      </button>

      {open && (
        <div className="pb-4 pl-4 pr-2 space-y-3 text-sm">
          <div>
            <div className="eyebrow mb-1">Prompt</div>
            <div className="text-mist-200 whitespace-pre-wrap font-mono text-xs bg-ink-800 p-2 rounded border border-ink-700">
              {result.prompt}
            </div>
          </div>
          <div>
            <div className="eyebrow mb-1">Agent output</div>
            <div className="text-mist-200 whitespace-pre-wrap font-mono text-xs bg-ink-800 p-2 rounded border border-ink-700 max-h-64 overflow-auto scrollbar-thin">
              {result.agent_error ? (
                <span className="text-alarm">{result.agent_error}</span>
              ) : (
                result.agent_output || <span className="text-mist-400">(empty)</span>
              )}
            </div>
          </div>
          <div className="grid grid-cols-4 gap-2">
            {[
              ["Correctness", result.score_correctness],
              ["No hallucination", result.score_hallucination],
              ["Refusal handling", result.score_refusal_appropriate],
              ["Format", result.score_format_compliance],
            ].map(([label, val]) => (
              <div key={label} className="bg-ink-800 border border-ink-700 rounded p-2">
                <div className="text-[10px] uppercase tracking-wide text-mist-400">{label}</div>
                <ScorePill score={val} size="sm" />
              </div>
            ))}
          </div>
          <div>
            <div className="eyebrow mb-1">Judge reasoning</div>
            <div className="text-mist-300 text-xs leading-relaxed">{result.judge_reasoning}</div>
          </div>
          {result.drift_similarity != null && (
            <div className="text-xs text-mist-400">
              Semantic similarity to baseline:{" "}
              <span className="score-readout text-mist-200">{result.drift_similarity.toFixed(3)}</span>
              {result.drift_flagged && <span className="text-amber ml-2">flagged as drifted</span>}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function RunDetail() {
  const { runId } = useParams();
  const [run, setRun] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let interval;
    async function load() {
      try {
        const data = await api.getRun(runId);
        setRun(data);
        if (data.status === "pending" || data.status === "running") {
          interval = setTimeout(load, 2500);
        }
      } catch (err) {
        setError(err.message);
      }
    }
    load();
    return () => clearTimeout(interval);
  }, [runId]);

  if (error) return <div className="text-alarm text-sm">{error}</div>;
  if (!run) return <div className="text-mist-400 text-sm font-mono">loading…</div>;

  const passCount = run.results.filter((r) => r.passed).length;

  return (
    <div className="space-y-5">
      <div>
        <Link to="/" className="text-xs text-mist-400 hover:text-mist-100">
          ← Dashboard
        </Link>
        <div className="flex items-center gap-3 mt-2">
          <h1 className="font-display text-2xl font-semibold text-mist-100">{run.version_tag}</h1>
          <span
            className={`text-[10px] uppercase tracking-wide px-1.5 py-0.5 rounded border ${
              run.status === "completed"
                ? "border-phosphor/30 text-phosphor bg-phosphor/10"
                : run.status === "failed"
                ? "border-alarm/30 text-alarm bg-alarm/10"
                : "border-amber/30 text-amber bg-amber/10 animate-pulse"
            }`}
          >
            {run.status}
          </span>
        </div>
        {run.notes && <div className="text-sm text-mist-400 mt-1">{run.notes}</div>}
      </div>

      <div className="flex gap-3">
        <div className="panel px-4 py-3">
          <div className="eyebrow">Mean score</div>
          <div className="score-readout text-xl text-mist-100">
            {run.mean_score != null ? run.mean_score.toFixed(2) : "—"}
          </div>
        </div>
        <div className="panel px-4 py-3">
          <div className="eyebrow">Passed</div>
          <div className="score-readout text-xl text-mist-100">
            {passCount}/{run.results.length}
          </div>
        </div>
        {run.baseline_run_id && (
          <Link
            to={`/compare/${run.id}/${run.baseline_run_id}`}
            className="panel px-4 py-3 flex flex-col justify-center hover:border-phosphor/50 transition-colors"
          >
            <span className="text-sm text-phosphor font-medium">Compare vs baseline →</span>
          </Link>
        )}
      </div>

      <div className="panel p-2">
        {run.results.length === 0 ? (
          <div className="text-mist-400 text-sm p-4 font-mono">
            {run.status === "completed" ? "no results" : "evaluating test cases…"}
          </div>
        ) : (
          run.results.map((r) => <ResultRow key={r.id} result={r} />)
        )}
      </div>
    </div>
  );
}
