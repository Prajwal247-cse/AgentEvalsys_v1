"""
The eval-runner core loop:

  for each test case in the run's suite:
      1. invoke the agent under test
      2. judge the output against the rubric
      3. embed the output and compare to the baseline run's output for the
         same test case (if a baseline is set) to flag semantic drift
      4. persist a Result row

  then roll up the run's mean_score and mark it completed.

Runs a bounded number of test cases concurrently since each one involves two
LLM calls (agent + judge) plus a local embedding.
"""
import asyncio
import logging

from sqlalchemy.orm import Session

from app.models import Result, Run, RunStatus, TestCase
from app.services import embeddings, judge as judge_service
from app.services.agent_client import invoke_agent

logger = logging.getLogger(__name__)

MAX_CONCURRENCY = 5


async def execute_run(db: Session, run: Run) -> Run:
    run.status = RunStatus.running
    db.commit()

    test_cases: list[TestCase] = list(run.suite.test_cases)
    baseline_outputs = _baseline_outputs_by_test_case(db, run.baseline_run_id) if run.baseline_run_id else {}

    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)

    async def process(tc: TestCase) -> Result:
        async with semaphore:
            return await _score_one_case(run, tc, baseline_outputs.get(tc.id))

    try:
        results = await asyncio.gather(*(process(tc) for tc in test_cases))
        for r in results:
            db.add(r)
        db.commit()

        scored = [r.overall_score for r in results if r.overall_score is not None]
        run.mean_score = sum(scored) / len(scored) if scored else None
        run.status = RunStatus.completed
        from datetime import datetime

        run.completed_at = datetime.utcnow()
        db.commit()
        db.refresh(run)
        return run
    except Exception:
        logger.exception("Run %s failed", run.id)
        run.status = RunStatus.failed
        db.commit()
        raise


def _baseline_outputs_by_test_case(db: Session, baseline_run_id: str) -> dict[str, tuple[str | None, list[float] | None]]:
    baseline_results = db.query(Result).filter(Result.run_id == baseline_run_id).all()
    return {r.test_case_id: (r.agent_output, r.embedding) for r in baseline_results}


async def _score_one_case(run: Run, tc: TestCase, baseline: tuple[str | None, list[float] | None] | None) -> Result:
    invocation = await invoke_agent(run.agent, tc.prompt)

    judged = await judge_service.judge_output(
        task_description=run.suite.task_description,
        test_prompt=tc.prompt,
        category=tc.category.value,
        agent_output=invocation.output,
        agent_error=invocation.error,
    )

    dims = [
        judged.get("score_correctness"),
        judged.get("score_hallucination"),
        judged.get("score_refusal_appropriate"),
        judged.get("score_format_compliance"),
    ]
    numeric_dims = [d for d in dims if d is not None]
    overall = sum(numeric_dims) / len(numeric_dims) if numeric_dims else None

    output_embedding = embeddings.embed(invocation.output) if invocation.output else None

    drift_similarity = None
    drift_flagged = None
    if baseline is not None and output_embedding:
        baseline_output, baseline_embedding = baseline
        if baseline_embedding:
            drift_similarity = embeddings.cosine_similarity(output_embedding, baseline_embedding)
        elif baseline_output:
            # Baseline predates embedding storage — embed on the fly rather than skip.
            drift_similarity = embeddings.cosine_similarity(output_embedding, embeddings.embed(baseline_output))
        drift_flagged = embeddings.is_drifted(drift_similarity)

    return Result(
        run_id=run.id,
        test_case_id=tc.id,
        agent_output=invocation.output,
        agent_error=invocation.error,
        latency_ms=invocation.latency_ms,
        score_correctness=judged.get("score_correctness"),
        score_hallucination=judged.get("score_hallucination"),
        score_refusal_appropriate=judged.get("score_refusal_appropriate"),
        score_format_compliance=judged.get("score_format_compliance"),
        overall_score=overall,
        passed=judged.get("passed"),
        judge_reasoning=judged.get("reasoning"),
        judge_raw=judged.get("raw"),
        embedding=output_embedding,
        drift_similarity=drift_similarity,
        drift_flagged=drift_flagged,
    )
