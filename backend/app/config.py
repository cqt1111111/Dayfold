import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


def _bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    llm_api_key: str | None = os.getenv("LLM_API_KEY")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    llm_model: str | None = os.getenv("LLM_MODEL")
    llm_reasoning_effort: str | None = os.getenv("LLM_REASONING_EFFORT")
    use_mock_llm: bool = _bool_env("USE_MOCK_LLM", False)
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./dayfold.db")
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
    llm_timeout_seconds: float = float(os.getenv("LLM_TIMEOUT_SECONDS", "10"))


settings = Settings()
