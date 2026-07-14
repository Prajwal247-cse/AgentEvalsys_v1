from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import SessionLocal, get_db
from app.models import Agent, Result, Run, RunStatus, TestCase, TestSuite
from app.schemas import ResultOut, RunCreate, RunDetailOut, RunDiffOut, RunOut
from app.services import runner
from app.services.diff import diff_runs

router = APIRouter(prefix="/runs", tags=["runs"])


@router.post("", response_model=RunOut, status_code=201)
def create_run(payload: RunCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    agent = db.get(Agent, payload.agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    suite = db.get(TestSuite, payload.suite_id)
    if not suite:
        raise HTTPException(404, "Suite not found")
    if suite.agent_id != agent.id:
        raise HTTPException(400, "Suite does not belong to this agent")
    if payload.baseline_run_id and not db.get(Run, payload.baseline_run_id):
        raise HTTPException(404, "baseline_run_id not found")
    if db.query(Run).filter(Run.agent_id == agent.id, Run.version_tag == payload.version_tag).first():
        raise HTTPException(409, f"Run with version_tag '{payload.version_tag}' already exists for this agent")

    run = Run(
        agent_id=agent.id,
        suite_id=suite.id,
        version_tag=payload.version_tag,
        notes=payload.notes,
        baseline_run_id=payload.baseline_run_id,
        status=RunStatus.pending,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    background_tasks.add_task(_run_in_background, run.id)
    return run


def _run_in_background(run_id: str) -> None:
    import asyncio

    db = SessionLocal()
    try:
        run = db.get(Run, run_id)
        asyncio.run(runner.execute_run(db, run))
    finally:
        db.close()


@router.get("", response_model=list[RunOut])
def list_runs(agent_id: str | None = None, db: Session = Depends(get_db)):
    q = db.query(Run)
    if agent_id:
        q = q.filter(Run.agent_id == agent_id)
    return q.order_by(Run.created_at.desc()).all()


@router.get("/{run_id}", response_model=RunDetailOut)
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(404, "Run not found")

    results = (
        db.query(Result)
        .options(joinedload(Result.test_case))
        .filter(Result.run_id == run_id)
        .all()
    )
    out = RunDetailOut.model_validate(run)
    out.results = [
        ResultOut(
            id=r.id,
            test_case_id=r.test_case_id,
            prompt=r.test_case.prompt,
            category=r.test_case.category,
            agent_output=r.agent_output,
            agent_error=r.agent_error,
            latency_ms=r.latency_ms,
            score_correctness=r.score_correctness,
            score_hallucination=r.score_hallucination,
            score_refusal_appropriate=r.score_refusal_appropriate,
            score_format_compliance=r.score_format_compliance,
            overall_score=r.overall_score,
            passed=r.passed,
            judge_reasoning=r.judge_reasoning,
            drift_similarity=r.drift_similarity,
            drift_flagged=r.drift_flagged,
        )
        for r in results
    ]
    return out


@router.get("/{run_id}/diff/{baseline_run_id}", response_model=RunDiffOut)
def get_diff(run_id: str, baseline_run_id: str, db: Session = Depends(get_db)):
    current_run = db.get(Run, run_id)
    baseline_run = db.get(Run, baseline_run_id)
    if not current_run or not baseline_run:
        raise HTTPException(404, "Run not found")
    if current_run.suite_id != baseline_run.suite_id:
        raise HTTPException(400, "Runs use different suites and cannot be meaningfully diffed")
    return diff_runs(db, baseline_run, current_run)
