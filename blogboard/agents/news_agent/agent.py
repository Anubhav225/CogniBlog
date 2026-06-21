import math

from blogboard.graph.state import BlogState
from blogboard.services.llm import LLMAgentService
from blogboard.config.settings import app_settings
from blogboard.services.prompt_manager import prompt_manager
from .prompts import NEWS_RESEARCH_PROMPT, NEWS_GENERATION_PROMPT


def _read_time(text: str) -> str:
    WORDS_PER_MINUTE = 200
    return f"{math.ceil(len(text.split()) / WORDS_PER_MINUTE)} min"


def news_node(state: BlogState) -> BlogState:
    """
    Generates an AI-news-style roundup post.

    NOTE: The original project used Tavily + Guardian web-search tools to pull
    live news before drafting. This Groq-only build removes that dependency:
    the "research" step now asks Groq to produce a brief from its own
    knowledge instead of live web search. This keeps the whole app
    functional with nothing but a GROQ_API_KEY, at the cost of the content
    reflecting the model's knowledge cutoff rather than real-time headlines.
    """
    print("  => [NewsAgent] Running...")

    domain = "ainews"
    topic = state.get("topic", "Latest AI News")

    tags_config = app_settings.tags.model_dump()
    cat_label = tags_config.get(domain, {}).get("label", domain)

    if state.get("dry_run"):
        print("  [DRY RUN] Skipping News Research & Generation.")
        return {
            **state,
            "domain": domain,
            "topic": topic,
            "news_data": "Dry run news data.",
            "content": f"# {topic}\n\nDry run AI News text.",
            "read_time": "1 min",
        }

    # --- Step 1: "Research" (Groq's own knowledge; only run once per loop) ---
    news_summary = state.get("news_data", "")
    if not news_summary:
        print("  [AGENT] Drafting research brief from model knowledge (no external search APIs)...")
        llm_service = LLMAgentService(temperature=0.5)
        research_prompt = NEWS_RESEARCH_PROMPT.format(topic=topic)
        research_res = llm_service.llm.invoke(research_prompt)
        news_summary = research_res.content.strip()
        print(f"  [AGENT] Formulated research context ({len(news_summary)} chars).")

    # --- Step 2: Generation ---
    print("  [AGENT] Drafting the news blog...")
    validator_feedback = ""
    if state.get("validator_feedback"):
        validator_feedback = f"CRITICAL FEEDBACK FROM PREVIOUS DRAFT. You must fix these issues:\n{state.get('validator_feedback')}"

    prompt = prompt_manager.get_prompt(
        prompt_name="News_Generation_Prompt",
        fallback_prompt=NEWS_GENERATION_PROMPT,
        cat_label=cat_label,
        topic=topic,
        news_context=news_summary,
        validator_feedback=validator_feedback,
    )

    llm_service_gen = LLMAgentService(temperature=0.4)  # Lower temperature for factual synthesis
    res_gen = llm_service_gen.llm.invoke(prompt)

    content = res_gen.content.strip()
    rt = _read_time(content)

    print(f"  [AGENT] Generated {len(content.split())} words. Read time: {rt}")

    return {
        **state,
        "domain": domain,
        "topic": topic,
        "news_data": news_summary,
        "content": content,
        "read_time": rt,
    }
