"""All conditional routing decisions for the marketing graph."""
from __future__ import annotations

from app.graph.state import AgentState


def route_entry(state: AgentState) -> str:
    """Regenerate/refine/generate skip the interview and go straight to generation."""
    action = state.get("action", "message")
    if action in {"regenerate", "refine", "generate"}:
        return "generate"
    return "converse"


def route_scope(state: AgentState) -> str:
    return "redirect" if state.get("route") == "redirect" else "feature_router"


def route_feature(state: AgentState) -> str:
    route = state.get("route")
    if route == "redirect":
        return "redirect"
    if route == "error":
        return "error"
    return "load_context"


def route_validation(state: AgentState) -> str:
    # Both branches pass through turn_budget_check so the 8-turn ceiling always applies.
    return "turn_budget_check"


def route_turn_budget(state: AgentState) -> str:
    route = state.get("route")
    if route == "generate":
        return "web_research"
    if route == "confirm":
        return "confirmation"
    return "ask_next_question"


def route_generation(state: AgentState) -> str:
    return "error" if state.get("route") == "error" else "quality_check"


def route_quality(state: AgentState) -> str:
    return "clarify" if state.get("route") == "clarify" else "completed"
