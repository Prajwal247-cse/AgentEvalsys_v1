from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Agent, Run, RunStatus
from app.schemas import AgentCreate, AgentOut, AgentWithTrend, RunScorePoint

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("", response_model=AgentOut, status_code=201)
def register_agent(payload: AgentCreate, db: Session = Depends(get_db)):
    if db.query(Agent).filter(Agent.name == payload.name).first():
        raise HTTPException(409, f"Agent named '{payload.name}' already exists")
    agent = Agent(**payload.model_dump())
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return agent


@router.get("", response_model=list[AgentWithTrend])
def list_agents(db: Session = Depends(get_db)):
    agents = db.query(Agent).order_by(Agent.created_at.desc()).all()
    out = []
    for agent in agents:
        completed_runs = (
            db.query(Run)
            .filter(Run.agent_id == agent.id, Run.status == RunStatus.completed)
            .order_by(Run.created_at.asc())
            .all()
        )
        trend = [
            RunScorePoint(
                run_id=r.id, version_tag=r.version_tag, mean_score=r.mean_score, created_at=r.created_at
            )
            for r in completed_runs
        ]
        item = AgentWithTrend.model_validate(agent)
        item.score_trend = trend
        out.append(item)
    return out


@router.get("/{agent_id}", response_model=AgentOut)
def get_agent(agent_id: str, db: Session = Depends(get_db)):
    agent = db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    return agent


@router.delete("/{agent_id}", status_code=204)
def delete_agent(agent_id: str, db: Session = Depends(get_db)):
    agent = db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    db.delete(agent)
    db.commit()
