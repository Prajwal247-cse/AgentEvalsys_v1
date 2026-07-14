"""
Central settings. Loaded from environment variables (see .env.example).
"""
import os
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://agenteval:agenteval@localhost:5432/agenteval",
    )
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")

    # Models used for the two distinct Claude roles in this system.
    generator_model: str = os.getenv("GENERATOR_MODEL", "claude-sonnet-5")
    judge_model: str = os.getenv("JUDGE_MODEL", "claude-sonnet-5")

    # Ollama settings
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_generator_model: str = os.getenv("OLLAMA_GENERATOR_MODEL", "llama3")
    ollama_judge_model: str = os.getenv("OLLAMA_JUDGE_MODEL", "llama3")
    use_ollama: bool = os.getenv("USE_OLLAMA", "false").lower() == "true"

    # sentence-transformers model for semantic drift embeddings.
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    # Below this cosine similarity to baseline, a test case is flagged as drifted.
    drift_similarity_threshold: float = float(
        os.getenv("DRIFT_SIMILARITY_THRESHOLD", "0.85")
    )

    # Timeout (seconds) when calling an agent-under-test's HTTP endpoint.
    agent_http_timeout: float = float(os.getenv("AGENT_HTTP_TIMEOUT", "30"))

    cors_origins: list[str] = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
