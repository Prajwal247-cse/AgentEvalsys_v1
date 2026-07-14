from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import agents, runs, suites

settings = get_settings()

app = FastAPI(title="AgentEval", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents.router)
app.include_router(suites.router)
app.include_router(runs.router)


@app.on_event("startup")
def on_startup():
    # For a hackathon/portfolio-scale project, create_all is fine. For anything
    # longer-lived, swap this for Alembic migrations.
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok"}
