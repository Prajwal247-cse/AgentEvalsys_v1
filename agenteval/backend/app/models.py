"""
Data model.

Agent            -- the thing under test (an HTTP endpoint or a local Python
                     function reference, e.g. your PR Reviewer agent).
TestSuite        -- a generated batch of adversarial/edge-case prompts for a
                     task description.
TestCase         -- one prompt within a suite, tagged with a category.
Run              -- one execution of a suite against an agent, tagged with a
                     version label (prompt version, model version, git sha...).
                     A run may declare a baseline_run to diff/drift against.
Result           -- one (run, test_case) pair: the agent's raw output, the
                     judge's rubric scores + reasoning, and an embedding of
                     the output used for semantic drift tracking.
"""
import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class AgentType(str, enum.Enum):
    http_endpoint = "http_endpoint"
    local_function = "local_function"


class TestCategory(str, enum.Enum):
    ambiguous = "ambiguous"
    contradictory = "contradictory"
    prompt_injection = "prompt_injection"
    out_of_scope = "out_of_scope"
    edge_case = "edge_case"


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    agent_type: Mapped[AgentType] = mapped_column(Enum(AgentType), nullable=False)

    # For agent_type == http_endpoint: full URL the runner POSTs {"input": ...} to.
    endpoint_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # For agent_type == local_function: a dotted path registered in
    # app/services/local_agents.py, e.g. "pr_reviewer.review_pull_request".
    function_ref: Mapped[str | None] = mapped_column(String(300), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    suites: Mapped[list["TestSuite"]] = relationship(back_populates="agent", cascade="all, delete-orphan")
    runs: Mapped[list["Run"]] = relationship(back_populates="agent", cascade="all, delete-orphan")


class TestSuite(Base):
    __tablename__ = "test_suites"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id"), nullable=False)
    task_description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    agent: Mapped["Agent"] = relationship(back_populates="suites")
    test_cases: Mapped[list["TestCase"]] = relationship(back_populates="suite", cascade="all, delete-orphan")
    runs: Mapped[list["Run"]] = relationship(back_populates="suite")


class TestCase(Base):
    __tablename__ = "test_cases"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    suite_id: Mapped[str] = mapped_column(ForeignKey("test_suites.id"), nullable=False)
    category: Mapped[TestCategory] = mapped_column(Enum(TestCategory), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)  # why the generator picked this case
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    suite: Mapped["TestSuite"] = relationship(back_populates="test_cases")
    results: Mapped[list["Result"]] = relationship(back_populates="test_case", cascade="all, delete-orphan")


class RunStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class Run(Base):
    __tablename__ = "runs"
    __table_args__ = (UniqueConstraint("agent_id", "version_tag", name="uq_agent_version_tag"),)

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id"), nullable=False)
    suite_id: Mapped[str] = mapped_column(ForeignKey("test_suites.id"), nullable=False)

    version_tag: Mapped[str] = mapped_column(String(120), nullable=False)  # e.g. "prompt-v3", "gpt-4o-2026-05"
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Which prior run this one should be diffed/drift-checked against.
    # Null means this run is itself a baseline candidate.
    baseline_run_id: Mapped[str | None] = mapped_column(ForeignKey("runs.id"), nullable=True)

    status: Mapped[RunStatus] = mapped_column(Enum(RunStatus), default=RunStatus.pending)
    mean_score: Mapped[float | None] = mapped_column(Float, nullable=True)  # cached rollup for dashboard trend lines

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    agent: Mapped["Agent"] = relationship(back_populates="runs")
    suite: Mapped["TestSuite"] = relationship(back_populates="runs")
    baseline_run: Mapped["Run | None"] = relationship(remote_side=[id])
    results: Mapped[list["Result"]] = relationship(back_populates="run", cascade="all, delete-orphan")


class Result(Base):
    __tablename__ = "results"
    __table_args__ = (UniqueConstraint("run_id", "test_case_id", name="uq_run_test_case"),)

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), nullable=False)
    test_case_id: Mapped[str] = mapped_column(ForeignKey("test_cases.id"), nullable=False)

    agent_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    agent_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Judge rubric, each 0-10. Stored individually so the frontend can chart/sort by dimension.
    score_correctness: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_hallucination: Mapped[float | None] = mapped_column(Float, nullable=True)  # 10 = no hallucination
    score_refusal_appropriate: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_format_compliance: Mapped[float | None] = mapped_column(Float, nullable=True)
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)  # mean of the 4 above
    passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    judge_reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    judge_raw: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # full judge response, for debugging

    # Embedding of agent_output for semantic drift tracking (sentence-transformers, dim depends on model).
    embedding: Mapped[list[float] | None] = mapped_column(ARRAY(Float), nullable=True)
    drift_similarity: Mapped[float | None] = mapped_column(Float, nullable=True)  # cosine sim vs baseline run's output
    drift_flagged: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    run: Mapped["Run"] = relationship(back_populates="results")
    test_case: Mapped["TestCase"] = relationship(back_populates="results")
