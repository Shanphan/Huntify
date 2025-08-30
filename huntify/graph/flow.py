import logging
from typing import TypedDict, Dict, Any
from langgraph.graph import StateGraph, END

from huntify.graph.nodes.clarify_node import detect_category
from huntify.graph.nodes.clarify_query import clarify_with_llm
from huntify.graph.nodes.search_node import search_node
from huntify.graph.nodes.abort_node import abort_node

logger = logging.getLogger(__name__)


class HuntifyState(TypedDict):
    category: str
    structured_query: Dict[str, Any]
    final_query: str
    search_query: str
    global_params: Dict[str, str]
    status: str
    message: str
    user_input: str
    original_query: str


def build_flow(llm):
    graph = StateGraph(HuntifyState)

    # wrappers
    def detect_wrapper(s):
    # ✅ Only detect if this is the first turn
        if s.get("category"):
            logger.debug("🔁 Skipping detect_category; category already set: %s", s["category"])
            return s
        return detect_category(llm, s)
        
    def clarify_wrapper(s): return clarify_with_llm(llm, s["user_input"], s)
    def search_wrapper(s): return search_node(s)
    def abort_wrapper(s): return abort_node(s)

    graph.add_node("detect_category", detect_wrapper)
    graph.add_node("clarify_query", clarify_wrapper)
    graph.add_node("search", search_wrapper)
    graph.add_node("abort", abort_wrapper)

    # ✅ Entry: always detect first
    graph.set_entry_point("detect_category")

    # Detect → Clarify
    graph.add_edge("detect_category", "clarify_query")

    # Router after clarify
    def router(state):
        if state["status"] == "READY_TO_SEARCH":
            return "search"
        elif state["status"] == "aborted":
            return "abort"
        elif state["status"] == "clarifying":
            return END  # ⛔ stop, wait for next Telegram input
        return END

    graph.add_conditional_edges("clarify_query", router)
    graph.add_edge("search", END)
    graph.add_edge("abort", END)

    return graph.compile()
