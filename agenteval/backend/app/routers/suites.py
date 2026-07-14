from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Agent, TestCase, TestSuite
from app.schemas import SuiteGenerateRequest, SuiteOut
from app.services.generator import generate_test_cases

router = APIRouter(prefix="/suites", tags=["suites"])


@router.post("/generate", response_model=SuiteOut, status_code=201)
async def generate_suite(payload: SuiteGenerateRequest, db: Session = Depends(get_db)):
    agent = db.get(Agent, payload.agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")

    try:
        cases = await generate_test_cases(payload.task_description, payload.num_cases)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Test case generation failed: {exc}") from None

    if not cases:
        raise HTTPException(502, "Generator returned no usable test cases")

    suite = TestSuite(agent_id=agent.id, task_description=payload.task_description)
    db.add(suite)
    db.flush()  # assign suite.id before attaching children

    for c in cases:
        db.add(TestCase(suite_id=suite.id, category=c["category"], prompt=c["prompt"], rationale=c.get("rationale")))

    db.commit()
    db.refresh(suite)
    return suite


@router.get("/{suite_id}", response_model=SuiteOut)
def get_suite(suite_id: str, db: Session = Depends(get_db)):
    suite = db.query(TestSuite).options(joinedload(TestSuite.test_cases)).filter(TestSuite.id == suite_id).first()
    if not suite:
        raise HTTPException(404, "Suite not found")
    return suite


@router.get("", response_model=list[SuiteOut])
def list_suites(agent_id: str | None = None, db: Session = Depends(get_db)):
    q = db.query(TestSuite).options(joinedload(TestSuite.test_cases))
    if agent_id:
        q = q.filter(TestSuite.agent_id == agent_id)
    return q.order_by(TestSuite.created_at.desc()).all()
