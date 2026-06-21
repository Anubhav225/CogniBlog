from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from blogboard.graph.state import BlogState
from blogboard.agents.tutorial_agent.agent import tutorial_node
from blogboard.agents.news_agent.agent import news_node
from blogboard.agents.validator_agent.agent import validator_node


def _route_start(state: BlogState) -> str:
    """Decides which generation track to take based on requested domain."""
    if state.get("skipped"):
        return END
    if state.get("domain") == "ainews":
        return "news_agent"
    return "tutorial_agent"


def _route_after_validator(state: BlogState) -> str:
    """Supervisor logic handling the revision loop."""
    if state.get("revision_needed"):
        if state.get("domain") == "ainews":
            return "news_agent"
        return "tutorial_agent"
    return END


def build_graph() -> StateGraph:
    builder = StateGraph(BlogState)

    builder.add_node("tutorial_agent", tutorial_node)
    builder.add_node("news_agent", news_node)
    builder.add_node("validator", validator_node)

    builder.add_conditional_edges(
        START,
        _route_start,
        {
            END: END,
            "news_agent": "news_agent",
            "tutorial_agent": "tutorial_agent",
        },
    )

    builder.add_edge("tutorial_agent", "validator")
    builder.add_edge("news_agent", "validator")

    builder.add_conditional_edges(
        "validator",
        _route_after_validator,
        {
            "tutorial_agent": "tutorial_agent",
            "news_agent": "news_agent",
            END: END,
        },
    )

    return builder.compile(checkpointer=InMemorySaver())


# Expose a factory rather than a module-level singleton — Streamlit re-imports
# modules across reruns, so building lazily avoids stale-checkpointer issues.
def get_graph():
    return build_graph()
