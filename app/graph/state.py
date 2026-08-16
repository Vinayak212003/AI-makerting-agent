"""LangGraph state. The Session object carries all persistent workflow memory."""
from __future__ import annotations

from typing import Any, TypedDict

from app.models.session import Session


class AgentState(TypedDict, total=False):
    session: Session              # persistent: context, turns, status, transcript
    user_message: str             # the message being processed this invocation
    action: str                   # message | generate | refine | regenerate
    refine_instruction: str
    assistant_message: str        # what the UI should display
    message_kind: str             # question | confirmation | redirect | result | error
    turn_consumed: bool
    error: str
    trace: list[str]              # node names visited (debugging + tests)


def new_state(session: Session, user_message: str = "", action: str = "message",
              refine_instruction: str = "") -> AgentState:
    return AgentState(
        session=session,
        user_message=user_message or "",
        action=action,
        refine_instruction=refine_instruction,
        assistant_message="",
        message_kind="chat",
        turn_consumed=False,
        error="",
        trace=[],
    )


def mark(state: AgentState, node: str) -> list[str]:
    trace = list(state.get("trace") or [])
    trace.append(node)
    return trace


def result_of(state: AgentState) -> dict[str, Any]:
    session: Session = state["session"]
    return {
        "session_id": session.session_id,
        "status": session.status,
        "turn_count": session.turn_count,
        "max_turns": session.max_turns,
        "assistant_message": state.get("assistant_message", ""),
        "message_kind": state.get("message_kind", "chat"),
        "final_markdown": session.final_markdown,
        "error": state.get("error", ""),
        "trace": state.get("trace", []),
    }
