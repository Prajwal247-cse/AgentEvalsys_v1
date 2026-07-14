import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../lib/api.js";
import ScorePill from "../components/ScorePill.jsx";
import CategoryBadge from "../components/CategoryBadge.jsx";

function DiffRow({ d }) {
  const [open, setOpen] = useState(false);
  const rowTone = d.regressed
    ? "border-l-2 border-l-alarm"
    : d.score_delta != null && d.score_delta > 0
    ? "border-l-2 border-l-phosphor"
    : "border-l-2 border-l-transparent";

  return (
    <div className={`border-b border-ink-700 last:border-b-0 ${rowTone}`}>
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center gap-3 py-2.5 pl-3 pr-2 text-left hover:bg-ink-800/50"
      >
        <CategoryBadge category={d.category} />
        <span className="text-sm text-mist-200 truncate flex-1">{d.prompt}</span>
        {d.drift_flagged && (
          <span className="text-[10px] uppercase tracking-wide px-1.5 py-0.5 rounded border border-amber/30 text-amber bg-amber/10 flex-shrink-0">
            drift
          </span>
        )}
        <ScorePill score={d.baseline_score} size="sm" />
        <span className="text-mist-400 text-xs">→</span>
        <ScorePill score={d.current_score} size="sm" />
        <span
          className={`score-readout text-xs w-14 text-right ${
            d.score_delta == null ? "text-mist-400" : d.score_delta < 0 ? "text-alarm" : d.score_delta > 0 ? "text-phosphor" : "text-mist-400"
          }`}
        >
          {d.score_delta != null ? (d.score_delta > 0 ? "+" : "") + d.score_delta.toFixed(1) : "—"}
        </span>
        <span className="text-mist-400 text-xs">{open ? "▲" : "▼"}</span>
      </button>

      {open && (
        <div className="pb-4 pl-6 pr-3 grid grid-cols-2 gap-3 text-xs">
          <div>
            <div className="eyebrow mb-1">Baseline output</div>
            <div className="font-mono text-mist-300 whitespace-pre-wrap bg-ink-800 border border-ink-700 rounded p-2 max-h-56 overflow-auto scrollbar-thin">
              {d.baseline_output || <span className="text-mist-400">(no result)</span>}
            </div>
          </div>
          <div>
            <div className="eyebrow mb-1">Current output</div>
            <div className="font-mono text-mist-300 whitespace-pre-wrap bg-ink-800 border border-ink-700 rounded p-2 max-h-56 overflow-auto scrollbar-thin">
              {d.current_output || <span className="text-mist-400">(no result)</span>}
            </div>
          </div>
          {d.drift_similarity != null && (
            <div className="col-span-2 text-mist-400">
              Semantic similarity: <span className="score-readout text-mist-200">{d.drift_similarity.toFixed(3)}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function CompareRuns() {
  const { currentRunId, baselineRunId } = useParams();
  const [diff, setDiff] = useState(null);
  const [error, setError] = useState(null);
  const [filter, setFilter] = useState("all"); // all | regressed | drift

  useEffect(() => {
    api.diffRuns(currentRunId, baselineRunId).then(setDiff).catch((e) => setError(e.message));
  }, [currentRunId, baselineRunId]);

  if (error) return <div className="text-alarm text-sm">{error}</div>;
  if (!diff) return <div className="text-mist-400 text-sm font-mono">loading…</div>;

  const visible = diff.diffs.filter((d) => {
    if (filter === "regressed") return d.regressed;
    if (filter === "drift") return d.drift_flagged;
    return true;
  });

  return (
    <div className="space-y-5">
      <div>
        <Link to={`/runs/${currentRunId}`} className="text-xs text-mist-400 hover:text-mist-100">
          ← Run detail
        </Link>
        <h1 className="font-display text-2xl font-semibold text-mist-100 mt-2">
          {diff.baseline_version_tag} <span className="text-mist-400 mx-1">vs</span> {diff.current_version_tag}
        </h1>
      </div>

      <div className="flex gap-3 flex-wrap">
        <div className="panel px-4 py-3">
          <div className="eyebrow">Mean score</div>
          <div className="score-readout text-lg text-mist-100">
            {diff.baseline_mean_score?.toFixed(2) ?? "—"} → {diff.current_mean_score?.toFixed(2) ?? "—"}
            {diff.mean_score_delta != null && (
              <span className={`ml-2 text-sm ${diff.mean_score_delta < 0 ? "text-alarm" : "text-phosphor"}`}>
                ({diff.mean_score_delta > 0 ? "+" : ""}
                {diff.mean_score_delta.toFixed(2)})
              </span>
            )}
          </div>
        </div>
        <div className="panel px-4 py-3">
          <div className="eyebrow">Regressions</div>
          <div className="score-readout text-lg text-alarm">{diff.regression_count}</div>
        </div>
        <div className="panel px-4 py-3">
          <div className="eyebrow">Improvements</div>
          <div className="score-readout text-lg text-phosphor">{diff.improvement_count}</div>
        </div>
        <div className="panel px-4 py-3">
          <div className="eyebrow">Drift flagged</div>
          <div className="score-readout text-lg text-amber">{diff.drift_flagged_count}</div>
        </div>
      </div>

      <div className="flex gap-2">
        {[
          ["all", "All cases"],
          ["regressed", "Regressions"],
          ["drift", "Drift flagged"],
        ].map(([key, label]) => (
          <button
            key={key}
            onClick={() => setFilter(key)}
            className={`text-xs px-3 py-1.5 rounded border ${
              filter === key ? "border-phosphor/50 text-phosphor bg-phosphor/10" : "border-ink-600 text-mist-400"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="panel p-2">
        {visible.length === 0 ? (
          <div className="text-mist-400 text-sm p-4 font-mono">no matching test cases</div>
        ) : (
          visible.map((d) => <DiffRow key={d.test_case_id} d={d} />)
        )}
      </div>
    </div>
  );
}
