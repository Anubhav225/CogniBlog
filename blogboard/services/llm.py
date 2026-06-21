"""
LLM Service — Groq only.

The original project additionally wired in Tavily + Guardian web-search
tools (via a LangGraph ReAct agent) for the News agent. Since this build
is Groq-only, the News agent now asks the Groq model to draft a roundup
straight from its own knowledge instead of calling external search APIs.
This keeps the whole pipeline working with nothing but a GROQ_API_KEY.
"""
from typing import Optional

from langchain_groq import ChatGroq

from blogboard.config.settings import app_settings


class LLMAgentService:
    """
    A core service class responsible for managing the Groq LLM connection.
    """

    def __init__(self, model_name: Optional[str] = None, temperature: Optional[float] = None):
        self.model_name = model_name or app_settings.llm.MODEL_NAME
        self.temperature = temperature if temperature is not None else app_settings.llm.TEMPERATURE
        self.api_key = app_settings.llm.API_KEY

        if not self.api_key:
            raise ValueError(
                "GROQ_API_KEY is missing. Set it in a .env file, as an environment "
                "variable, or via the Streamlit sidebar before running the pipeline."
            )

        self.llm = self._initialize_llm()

    def _initialize_llm(self) -> ChatGroq:
        return ChatGroq(
            model=self.model_name,
            temperature=self.temperature,
            api_key=self.api_key,
        )
