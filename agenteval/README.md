# AgentEval

A full-stack LLM evaluation & observability platform: register an agent under
test, auto-generate adversarial test suites with Claude, run evals scored by
a separate Claude "judge" against a fixed rubric, track score regressions
across versions, and flag semantic drift in agent outputs over time.

## Architecture

```
agenteval/
  backend/    FastAPI + SQLAlchemy + PostgreSQL
    app/
      models.py            Agent, TestSuite, TestCase, Run, Result
      schemas.py            Pydantic request/response models
      routers/               agents.py, suites.py, runs.py
      services/
        agent_client.py     invokes the agent under test (HTTP or local fn)
        local_agents.py      registry for in-process agents like PR Reviewer
        generator.py         Claude call -> adversarial test cases
        judge.py              Claude call -> rubric scores + reasoning
        runner.py             core eval loop (the heart of the system)
        embeddings.py        sentence-transformers + cosine similarity
        diff.py                 run-vs-run regression + drift diffing
  frontend/   React + Vite + Tailwind + Recharts
    src/pages/    Dashboard, RunDetail, CompareRuns
```

## How an eval run flows

1. **Register an agent** — either an HTTP endpoint (`POST {"input": prompt}`)
   or a local Python function reference wired up in
   `backend/app/services/local_agents.py` (useful for testing your own
   in-process projects, e.g. the Agentic PR Reviewer, without standing up a
   server).
2. **Generate a suite** — give a task description; Claude generates 15-20
   test cases spanning five categories: ambiguous input, contradictory
   instructions, prompt injection, out-of-scope requests, and general edge
   cases.
3. **Launch a run** — tag it with a version (`prompt-v3`, a model name, a git
   sha, whatever you're tracking) and optionally point it at a baseline run.
   For each test case: the agent is invoked, a separate judge Claude call
   scores the output on correctness / hallucination / refusal-appropriateness
   / format compliance, the output is embedded with sentence-transformers,
   and — if a baseline is set — cosine similarity against the baseline's
   output for that same test case flags semantic drift.
4. **Inspect and diff** — the dashboard shows a score trend line per agent;
   the run detail view lists every test case with pass/fail, judge reasoning,
   and drift flags; the compare view diffs two runs side-by-side, sorted so
   the biggest regressions surface first.

## Running it locally

### 1. Postgres

```bash
docker compose up -d
```

### 2. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in ANTHROPIC_API_KEY
uvicorn app.main:app --reload
```

The API boots at `http://localhost:8000` (interactive docs at `/docs`) and
creates tables on startup.

### 3. Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Opens at `http://localhost:5173`.

## Wiring up your own agent for local testing

Edit `backend/app/services/local_agents.py`:

```python
from pr_reviewer.agent import run_review  # your actual entry point

async def pr_reviewer(prompt: str) -> str:
    return await run_review(prompt)

REGISTRY = {
    "pr_reviewer": pr_reviewer,
}
```

Then register an agent with `agent_type="local_function"` and
`function_ref="pr_reviewer"` — no HTTP server required.

## Notes / next steps

- `create_all()` is used for schema setup, which is fine for a portfolio
  project; swap in Alembic migrations if this grows past single-developer use.
- The judge and generator are deliberately separate Claude calls with
  distinct system prompts, so the model scoring an output was never involved
  in producing the test case or (in the run's own history) the output itself.
- Regression threshold (score drop ≥ 1.0) and drift threshold (cosine
  similarity < 0.85) are both configurable — see `diff.py` and `.env`.
