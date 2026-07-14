from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.models import AgentType, RunStatus, TestCategory


# ---------- Agent ----------

class AgentCreate(BaseModel):
    name: str
    description: str | None = None
    agent_type: AgentType
    endpoint_url: str | None = None
    function_ref: str | None = None

    @model_validator(mode="after")
    def check_target(self):
        if self.agent_type == AgentType.http_endpoint and not self.endpoint_url:
            raise ValueError("endpoint_url is required when agent_type is http_endpoint")
        if self.agent_type == AgentType.local_function and not self.function_ref:
            raise ValueError("function_ref is required when agent_type is local_function")
        return self


class AgentOut(BaseModel):
    id: str
    name: str
    description: str | None
    agent_type: AgentType
    endpoint_url: str | None
    function_ref: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class AgentWithTrend(AgentOut):
    """Agent plus a compact score history for the dashboard trend line."""
    score_trend: list["RunScorePoint"] = []


class RunScorePoint(BaseModel):
    run_id: str
    version_tag: str
    mean_score: float | None
    created_at: datetime


# ---------- Test suite / cases ----------

class SuiteGenerateRequest(BaseModel):
    agent_id: str
    task_description: str
    num_cases: int = Field(default=18, ge=5, le=30)


class TestCaseOut(BaseModel):
    id: str
    category: TestCategory
    prompt: str
    rationale: str | None

    class Config:
        from_attributes = True


class SuiteOut(BaseModel):
    id: str
    agent_id: str
    task_description: str
    created_at: datetime
    test_cases: list[TestCaseOut] = []

    class Config:
        from_attributes = True


# ---------- Runs ----------

class RunCreate(BaseModel):
    agent_id: str
    suite_id: str
    version_tag: str
    notes: str | None = None
    baseline_run_id: str | None = None


class ResultOut(BaseModel):
    id: str
    test_case_id: str
    prompt: str | None = None  # populated from joined test_case for convenience
    category: TestCategory | None = None
    agent_output: str | None
    agent_error: str | None
    latency_ms: int | None
    score_correctness: float | None
    score_hallucination: float | None
    score_refusal_appropriate: float | None
    score_format_compliance: float | None
    overall_score: float | None
    passed: bool | None
    judge_reasoning: str | None
    drift_similarity: float | None
    drift_flagged: bool | None

    class Config:
        from_attributes = True


class RunOut(BaseModel):
    id: str
    agent_id: str
    suite_id: str
    version_tag: str
    notes: str | None
    baseline_run_id: str | None
    status: RunStatus
    mean_score: float | None
    created_at: datetime
    completed_at: datetime | None

    class Config:
        from_attributes = True


class RunDetailOut(RunOut):
    results: list[ResultOut] = []


# ---------- Diff ----------

class TestCaseDiff(BaseModel):
    test_case_id: str
    prompt: str
    category: TestCategory
    baseline_score: float | None
    current_score: float | None
    score_delta: float | None  # current - baseline; negative = regression
    baseline_output: str | None
    current_output: str | None
    drift_similarity: float | None
    drift_flagged: bool | None
    regressed: bool


class RunDiffOut(BaseModel):
    baseline_run_id: str
    current_run_id: str
    baseline_version_tag: str
    current_version_tag: str
    baseline_mean_score: float | None
    current_mean_score: float | None
    mean_score_delta: float | None
    regression_count: int
    improvement_count: int
    drift_flagged_count: int
    diffs: list[TestCaseDiff]
