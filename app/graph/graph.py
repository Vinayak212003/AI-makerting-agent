"""LangGraph assembly for the guided marketing workflow."""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.graph.nodes import make_nodes
from app.graph.routing import (route_entry, route_feature, route_generation, route_quality,
                               route_scope, route_turn_budget, route_validation)
from app.graph.state import AgentState
from app.services.deps import Deps


def build_graph(deps: Deps):
    """Compile the marketing agent graph.

    START
      ├─(regenerate/refine)→ web_research → generate_output ─┐
      └─(message)→ scope_guard ─┬─ off-topic → redirect → END │
                                └─ feature_router ─┬─ switch → redirect → END
                                                   └─ load_context
                                                        → extract_information
                                                        → validate_required_fields
                                                        → turn_budget_check
                                                             ├─ ask_next_question → END
                                                             ├─ confirmation      → END
                                                             └─ web_research ──────┘
      generate_output → quality_check ─┬─ pass → completed → END
                                       └─ fail(+turns) → clarify → END
    """
    nodes = make_nodes(deps)
    graph = StateGraph(AgentState)

    for name, fn in nodes.items():
        graph.add_node(name, fn)

    graph.add_conditional_edges(
        START, route_entry, {"converse": "scope_guard", "generate": "web_research"})

    graph.add_conditional_edges(
        "scope_guard", route_scope, {"redirect": "redirect", "feature_router": "feature_router"})
    graph.add_edge("redirect", END)

    graph.add_conditional_edges(
        "feature_router", route_feature,
        {"redirect": "redirect", "error": "error", "load_context": "load_context"})

    graph.add_edge("load_context", "extract_information")
    graph.add_edge("extract_information", "validate_required_fields")
    graph.add_conditional_edges(
        "validate_required_fields", route_validation, {"turn_budget_check": "turn_budget_check"})

    graph.add_conditional_edges(
        "turn_budget_check", route_turn_budget,
        {"ask_next_question": "ask_next_question", "confirmation": "confirmation",
         "web_research": "web_research"})

    graph.add_edge("ask_next_question", END)
    graph.add_edge("confirmation", END)
    graph.add_edge("web_research", "generate_output")

    graph.add_conditional_edges(
        "generate_output", route_generation,
        {"quality_check": "quality_check", "error": "error"})
    graph.add_conditional_edges(
        "quality_check", route_quality, {"completed": "completed", "clarify": "clarify"})

    graph.add_edge("completed", END)
    graph.add_edge("clarify", END)
    graph.add_edge("error", END)

    return graph.compile()
