"""
Application settings for BlogBoard (Streamlit Edition).

This build is intentionally Groq-only:
  - The only REQUIRED secret is GROQ_API_KEY.
  - Everything else (Tavily/Guardian news search, Cloudflare R2 storage,
    Opik prompt management, Sentry error tracking) has been removed or
    made fully optional so the app runs end-to-end with just a Groq key.

Settings are read from, in order of priority:
  1. Actual environment variables (e.g. set by Streamlit secrets / OS)
  2. A local `.env` file in the project root
"""
import os
from pathlib import Path
from typing import Dict, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field

# ── Load .env from project root (one level above the `blogboard` package) ───
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(dotenv_path=ROOT_DIR / ".env", override=False)


class LLMSettings(BaseModel):
    """Groq LLM configuration. GROQ_API_KEY is the only mandatory secret."""
    API_KEY: str = ""
    MODEL_NAME: str = "llama-3.3-70b-versatile"
    TEMPERATURE: float = 1.0


class TagSettings(BaseModel):
    """Domain/category metadata used to label generated articles."""
    ml: Dict[str, str] = {"label": "Machine Learning", "shortLabel": "ML"}
    dl: Dict[str, str] = {"label": "Deep Learning", "shortLabel": "DL"}
    statistics: Dict[str, str] = {"label": "Statistics for AI", "shortLabel": "Stats"}
    nlp: Dict[str, str] = {"label": "Natural Language Processing", "shortLabel": "NLP"}
    cv: Dict[str, str] = {"label": "Computer Vision", "shortLabel": "CV"}
    genai: Dict[str, str] = {"label": "Generative AI", "shortLabel": "Gen AI"}
    ainews: Dict[str, str] = {"label": "AI News", "shortLabel": "AI News"}


class Settings(BaseModel):
    llm: LLMSettings = Field(default_factory=LLMSettings)
    tags: TagSettings = Field(default_factory=TagSettings)

    # Where generated articles + registries are stored locally.
    data_dir: Path = ROOT_DIR / "blogboard" / "data" / "blogs"


def _build_settings() -> Settings:
    api_key = (
        os.getenv("GROQ_API_KEY")
        or os.getenv("groq_api_key")
        or os.getenv("LLM__API_KEY")
        or os.getenv("llm__api_key")
        or ""
    )
    model_name = os.getenv("GROQ_MODEL_NAME", "llama-3.3-70b-versatile")
    try:
        temperature = float(os.getenv("LLM_TEMPERATURE", "1.0"))
    except ValueError:
        temperature = 1.0

    return Settings(
        llm=LLMSettings(API_KEY=api_key, MODEL_NAME=model_name, TEMPERATURE=temperature)
    )


app_settings = _build_settings()


def set_runtime_api_key(api_key: str) -> None:
    """
    Allows the Streamlit UI to inject an API key typed into a text box at
    runtime (useful when no .env file is present), without restarting the app.
    """
    app_settings.llm.API_KEY = api_key
    os.environ["GROQ_API_KEY"] = api_key
