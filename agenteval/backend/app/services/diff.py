"""
Diffs two runs of the same suite: per-test-case score deltas, flags
regressions (score dropped), and surfaces drift flags.
"""
from sqlalchemy.orm import Session

from app.models import Result, Run, TestCase

REGRESSION_THRESHOLD = 1.0  # a score drop >= this many points counts as a regression


def diff_runs(db: Session, baseline_run: Run, current_run: Run) -> dict:
    baseline_results = {r.test_case_id: r for r in db.query(Result).filter(Result.run_id == baseline_run.id).all()}
    current_results = {r.test_case_id: r for r in db.query(Result).filter(Result.run_id == current_run.id).all()}
    test_cases = {tc.id: tc for tc in db.query(TestCase).filter(TestCase.suite_id == current_run.suite_id).all()}

    diffs = []
    regression_count = 0
    improvement_count = 0
    drift_flagged_count = 0

    for tc_id, tc in test_cases.items():
        b = baseline_results.get(tc_id)
        c = current_results.get(tc_id)
        b_score = b.overall_score if b else None
        c_score = c.overall_score if c else None
        delta = (c_score - b_score) if (b_score is not None and c_score is not None) else None
        regressed = delta is not None and delta <= -REGRESSION_THRESHOLD
        if regressed:
            regression_count += 1
        elif delta is not None and delta >= REGRESSION_THRESHOLD:
            improvement_count += 1
        if c and c.drift_flagged:
            drift_flagged_count += 1

        diffs.append(
            {
                "test_case_id": tc_id,
                "prompt": tc.prompt,
                "category": tc.category,
                "baseline_score": b_score,
                "current_score": c_score,
                "score_delta": delta,
                "baseline_output": b.agent_output if b else None,
                "current_output": c.agent_output if c else None,
                "drift_similarity": c.drift_similarity if c else None,
                "drift_flagged": c.drift_flagged if c else None,
                "regressed": regressed,
            }
        )

    # Show the biggest regressions first so they're immediately visible.
    diffs.sort(key=lambda d: (d["score_delta"] is None, d["score_delta"] or 0))

    mean_delta = (
        (current_run.mean_score - baseline_run.mean_score)
        if (current_run.mean_score is not None and baseline_run.mean_score is not None)
        else None
    )

    return {
        "baseline_run_id": baseline_run.id,
        "current_run_id": current_run.id,
        "baseline_version_tag": baseline_run.version_tag,
        "current_version_tag": current_run.version_tag,
        "baseline_mean_score": baseline_run.mean_score,
        "current_mean_score": current_run.mean_score,
        "mean_score_delta": mean_delta,
        "regression_count": regression_count,
        "improvement_count": improvement_count,
        "drift_flagged_count": drift_flagged_count,
        "diffs": diffs,
    }
