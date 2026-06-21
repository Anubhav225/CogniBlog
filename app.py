"""
BlogBoard — Streamlit Edition
==============================
A multi-agent (LangGraph + Groq) blog-post generator with a Streamlit UI.

Pipeline:
  TutorialAgent  -> picks a topic + writes a draft   (for ml/dl/nlp/cv/genai/statistics)
  NewsAgent      -> drafts an AI-news roundup          (for the 'ainews' domain)
  ValidatorAgent -> reviews the draft, approves or sends back for revision

Run with:
    streamlit run app.py
"""
import sys
import time
import traceback
from datetime import datetime, timezone, timedelta
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from blogboard.config.settings import app_settings, set_runtime_api_key
from blogboard.services.storage import LocalStorageService


# ─────────────────────────────────────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BlogBoard — Multi-Agent Blog Generator",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded",
)

DOMAIN_OPTIONS = list(app_settings.tags.model_dump().keys())  # ml, dl, statistics, nlp, cv, genai, ainews


def today_ist() -> str:
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(ist).strftime("%Y-%m-%d")


# ─────────────────────────────────────────────────────────────────────────────
# Session state defaults
# ─────────────────────────────────────────────────────────────────────────────
if "run_log" not in st.session_state:
    st.session_state.run_log = []
if "final_state" not in st.session_state:
    st.session_state.final_state = None
if "is_running" not in st.session_state:
    st.session_state.is_running = False


def log(msg: str):
    st.session_state.run_log.append(msg)


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar — API key + generation controls
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📝 BlogBoard")
    st.caption("Multi-agent blog generator — powered by Groq + LangGraph")

    st.subheader("🔑 Groq API Key")
    has_env_key = bool(app_settings.llm.API_KEY)
    if has_env_key:
        st.success("API key loaded from .env / environment.")
        key_input = st.text_input(
            "Override API key (optional)", type="password", placeholder="gsk_..."
        )
        if key_input:
            set_runtime_api_key(key_input)
            st.info("Using the overridden key for this session.")
    else:
        key_input = st.text_input(
            "GROQ_API_KEY", type="password", placeholder="gsk_...",
            help="Get a free key at console.groq.com",
        )
        if key_input:
            set_runtime_api_key(key_input)
            st.success("API key set for this session.")

    st.divider()
    st.subheader("⚙️ Generation Settings")

    mode = st.radio(
        "What do you want to generate?",
        options=["Auto-pick a tutorial topic", "Specific tutorial topic", "AI News roundup"],
        index=0,
    )

    chosen_domain = None
    chosen_topic = None
    chosen_subtopics = ""

    if mode == "Specific tutorial topic":
        chosen_domain = st.selectbox(
            "Domain",
            options=[d for d in DOMAIN_OPTIONS if d != "ainews"],
            format_func=lambda d: app_settings.tags.model_dump()[d]["label"],
        )
        chosen_topic = st.text_input("Topic", placeholder="e.g. Attention Mechanisms in Transformers")
        chosen_subtopics = st.text_input(
            "Subtopics (comma-separated, optional)",
            placeholder="e.g. self-attention, multi-head attention, positional encoding",
        )
    elif mode == "AI News roundup":
        chosen_topic = st.text_input(
            "News focus topic", value="Latest AI News",
            placeholder="e.g. Latest developments in open-source LLMs",
        )

    date_str = st.date_input("Target date", value=datetime.now()).strftime("%Y-%m-%d")
    dry_run = st.checkbox(
        "Dry run (no LLM calls, no files written — just test the pipeline wiring)",
        value=False,
    )
    model_name = st.text_input("Groq model", value=app_settings.llm.MODEL_NAME)
    temperature = st.slider("Base temperature", 0.0, 1.5, float(app_settings.llm.TEMPERATURE), 0.05)

    st.divider()
    generate_clicked = st.button(
        "🚀 Generate Article", type="primary", use_container_width=True,
        disabled=st.session_state.is_running,
    )

    st.divider()
    st.caption(
        "This build is Groq-only: news roundups are drafted from the model's "
        "own knowledge rather than live web search, and articles are saved "
        "to your local disk under `blogboard/data/blogs/` instead of a cloud bucket."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Tabs
# ─────────────────────────────────────────────────────────────────────────────
tab_generate, tab_library = st.tabs(["🛠️ Generate", "📚 Article Library"])


# ─────────────────────────────────────────────────────────────────────────────
# Generation logic
# ─────────────────────────────────────────────────────────────────────────────
def run_pipeline(initial_state: dict):
    """Runs the LangGraph pipeline, streaming progress into the UI."""
    from blogboard.graph.graph import get_graph  # local import: needs API key set first

    app_settings.llm.MODEL_NAME = model_name
    app_settings.llm.TEMPERATURE = temperature

    graph = get_graph()
    config = {
        "configurable": {"thread_id": f"blogboard-streamlit-{int(time.time())}"},
        "recursion_limit": 50,
    }

    progress = st.progress(0, text="Starting pipeline...")
    status_box = st.empty()
    step_count = 0
    max_expected_steps = 8  # generous estimate to keep the progress bar moving

    final_state = None
    for step_output in graph.stream(initial_state, config=config):
        step_count += 1
        node_name = list(step_output.keys())[0]
        node_state = step_output[node_name]
        final_state = node_state

        pct = min(95, int((step_count / max_expected_steps) * 100))
        progress.progress(pct, text=f"Running: {node_name}")

        if node_name == "tutorial_agent":
            status_box.info(f"✍️ **Tutorial Agent** — drafting on topic: *{node_state.get('topic', '...')}*")
        elif node_name == "news_agent":
            status_box.info(f"📰 **News Agent** — drafting AI news roundup: *{node_state.get('topic', '...')}*")
        elif node_name == "validator":
            if node_state.get("revision_needed"):
                status_box.warning(
                    f"🔁 **Validator** rejected the draft — sending back for revision "
                    f"(attempt {node_state.get('revision_count', 1)})."
                )
            else:
                status_box.success(f"✅ **Validator** approved the draft: *{node_state.get('title', '...')}*")

        log(f"[{node_name}] -> {('revision needed' if node_state.get('revision_needed') else 'ok')}")

    progress.progress(100, text="Done!")
    return final_state


with tab_generate:
    st.header("Generate a new article")
    st.markdown(
        "Pick a mode in the sidebar, then click **Generate Article**. "
        "The Tutorial/News agent will draft content, and the Validator agent "
        "will review it — looping back for revisions (max 3) before approving."
    )

    log_container = st.container()

    if generate_clicked:
        if not app_settings.llm.API_KEY:
            st.error("Please enter your Groq API key in the sidebar before generating.")
        else:
            st.session_state.is_running = True
            st.session_state.run_log = []
            st.session_state.final_state = None

            initial_state = {"date": date_str, "dry_run": dry_run}

            if mode == "Specific tutorial topic":
                if not chosen_topic:
                    st.error("Please enter a topic, or switch to 'Auto-pick a tutorial topic'.")
                    st.session_state.is_running = False
                    st.stop()
                initial_state["domain"] = chosen_domain
                initial_state["topic"] = chosen_topic
                initial_state["subtopics"] = chosen_subtopics
            elif mode == "AI News roundup":
                initial_state["domain"] = "ainews"
                initial_state["topic"] = chosen_topic or "Latest AI News"

            try:
                with st.spinner("Running multi-agent pipeline..."):
                    final_state = run_pipeline(initial_state)
                st.session_state.final_state = final_state
                st.session_state.is_running = False
            except Exception as e:
                st.session_state.is_running = False
                st.error(f"Pipeline failed: {e}")
                with st.expander("Full traceback"):
                    st.code(traceback.format_exc())

    if st.session_state.run_log:
        with st.expander("📜 Agent execution log", expanded=False):
            for line in st.session_state.run_log:
                st.text(line)

    fs = st.session_state.final_state
    if fs:
        st.divider()
        if dry_run:
            st.success("Dry run completed — no files were written.")
            c1, c2, c3 = st.columns(3)
            c1.metric("Domain", fs.get("domain", "?"))
            c2.metric("Topic", fs.get("topic", "?"))
            c3.metric("Would-be path", f"{fs.get('domain','?')}/{fs.get('slug','?')}.md")
        else:
            st.subheader("🎉 Article generated successfully")
            c1, c2, c3 = st.columns(3)
            c1.metric("Domain", fs.get("domain", "?"))
            c2.metric("Read time", fs.get("read_time", "?"))
            c3.metric("Revisions needed", fs.get("revision_count", 0))

            st.markdown(f"### {fs.get('title', 'Untitled')}")
            st.caption(fs.get("description", ""))
            st.caption(f"Saved to: `{fs.get('md_path', '?')}`")

            with st.expander("📄 View generated Markdown", expanded=True):
                st.markdown(fs.get("content", ""))

            st.download_button(
                "⬇️ Download Markdown",
                data=fs.get("content", ""),
                file_name=f"{fs.get('slug', 'article')}.md",
                mime="text/markdown",
            )


# ─────────────────────────────────────────────────────────────────────────────
# Library tab — browse everything generated so far
# ─────────────────────────────────────────────────────────────────────────────
with tab_library:
    st.header("Article Library")
    st.caption("Everything generated so far, read straight from `blogboard/data/blogs/`.")

    storage = LocalStorageService()
    all_articles = storage.list_all_articles()

    if not all_articles:
        st.info("No articles generated yet. Head to the Generate tab to create your first one.")
    else:
        domains_present = sorted({a.get("category", "?") for a in all_articles})
        filter_domain = st.selectbox("Filter by domain", options=["All"] + domains_present)

        filtered = all_articles if filter_domain == "All" else [
            a for a in all_articles if a.get("category") == filter_domain
        ]

        st.caption(f"{len(filtered)} article(s)")

        for article in filtered:
            with st.expander(f"**{article.get('title', 'Untitled')}**  ·  {article.get('date', '')}"):
                st.caption(article.get("description", ""))
                meta_cols = st.columns(4)
                meta_cols[0].write(f"**Category:** {article.get('category')}")
                meta_cols[1].write(f"**Read time:** {article.get('readTime')}")
                meta_cols[2].write(f"**Slug:** {article.get('id', '').split('/')[-1]}")
                meta_cols[3].write(f"**File:** `{article.get('file')}`")

                md_path = app_settings.data_dir / article.get("file", "")
                if md_path.exists():
                    content = md_path.read_text(encoding="utf-8")
                    st.markdown(content)
                    st.download_button(
                        "⬇️ Download Markdown",
                        data=content,
                        file_name=Path(article.get("file", "article.md")).name,
                        mime="text/markdown",
                        key=f"dl_{article.get('id')}",
                    )
                else:
                    st.warning("Markdown file not found on disk.")
