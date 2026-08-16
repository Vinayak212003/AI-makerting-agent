"""Session lifecycle: creation, graph execution, refinement, and feature switching."""
from __future__ import annotations

import logging
from typing import Any

from app.config import Settings, get_settings
from app.features.registry import DEFAULT_FEATURE, get_feature
from app.graph.graph import build_graph
from app.graph.state import new_state, result_of
from app.models.session import Session, Status
from app.services.csv_utils import dataset_to_context_text
from app.services.deps import Deps, build_deps

logger = logging.getLogger(__name__)


class SessionManager:
    """Owns sessions and runs the compiled LangGraph for each user action."""

    def __init__(self, deps: Deps | None = None, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.deps = deps or build_deps(self.settings)
        self.graph = build_graph(self.deps)
        self.sessions: dict[str, Session] = {}

    # ---------------- lifecycle ----------------
    def start_session(self, feature: str = DEFAULT_FEATURE,
                      carry_context_from: str | None = None) -> Session:
        spec = get_feature(feature)
        session = Session(feature=spec.key, max_turns=self.settings.max_turns,
                          status=Status.COLLECTING_CONTEXT.value)

        if carry_context_from and carry_context_from in self.sessions:
            previous = self.sessions[carry_context_from]
            session.context = previous.context.model_copy(deep=True)
            # A new workflow must not inherit the previous deliverable's inputs.
            session.context.metrics_data = ""
            session.context.source_content = ""
            session.notes.append("Marketing context carried over from your previous session.")

        greeting = (f"**{spec.icon} {spec.title}** — {spec.tagline}\n\n{spec.opening_question}")
        session.turn_count = 1                     # the opening question is turn 1 of 8
        session.add_message("assistant", greeting, kind="question")
        self.sessions[session.session_id] = session
        return session

    def get(self, session_id: str) -> Session:
        session = self.sessions.get(session_id)
        if session is None:
            raise KeyError("That marketing session no longer exists. Start a new task.")
        return session

    # ---------------- actions ----------------
    def _run(self, session: Session, user_message: str = "", action: str = "message",
             refine_instruction: str = "") -> dict[str, Any]:
        state = new_state(session, user_message, action, refine_instruction)
        try:
            final = self.graph.invoke(state)
        except Exception as exc:  # last-resort guard: the UI must never crash
            logger.exception("Graph execution failed")
            session.status = Status.ERROR.value
            message = ("⚠️ Something went wrong while processing that step. Your marketing "
                       "context is safe — please try again.")
            session.add_message("assistant", message, kind="error")
            session.errors.append(f"{type(exc).__name__}: {exc}"[:300])
            return {"session_id": session.session_id, "status": session.status,
                    "turn_count": session.turn_count, "max_turns": session.max_turns,
                    "assistant_message": message, "message_kind": "error",
                    "final_markdown": session.final_markdown, "error": str(exc)[:300],
                    "trace": []}
        session.llm_calls = self.deps.llm_calls
        return result_of(final)

    def send_message(self, session_id: str, text: str) -> dict[str, Any]:
        session = self.get(session_id)
        if session.is_completed:
            message = ("This marketing task is completed. Use **Refine** to adjust the result, "
                       "or start a new marketing task.")
            session.add_message("assistant", message, kind="result")
            return {"session_id": session.session_id, "status": session.status,
                    "turn_count": session.turn_count, "max_turns": session.max_turns,
                    "assistant_message": message, "message_kind": "result",
                    "final_markdown": session.final_markdown, "error": "", "trace": []}
        if session.turn_count >= session.max_turns and not session.final_output:
            return self._run(session, text, action="generate")
        return self._run(session, text, action="message")

    def force_generate(self, session_id: str) -> dict[str, Any]:
        return self._run(self.get(session_id), action="generate")

    def regenerate(self, session_id: str) -> dict[str, Any]:
        session = self.get(session_id)
        session.quality_retries = 0
        return self._run(session, action="regenerate")

    def refine(self, session_id: str, instruction: str) -> dict[str, Any]:
        session = self.get(session_id)
        if session.refinements_used >= self.settings.max_refinements:
            message = (f"You've used all {self.settings.max_refinements} refinements for this "
                       f"task. Start a new session to go further — your context carries over.")
            session.add_message("assistant", message, kind="result")
            return {"session_id": session.session_id, "status": session.status,
                    "turn_count": session.turn_count, "max_turns": session.max_turns,
                    "assistant_message": message, "message_kind": "result",
                    "final_markdown": session.final_markdown, "error": "", "trace": []}
        session.refinements_used += 1
        session.add_message("user", f"[refine] {instruction}")
        session.quality_retries = 0
        return self._run(session, instruction, action="refine", refine_instruction=instruction)

    # ---------------- direct context input (UI widgets) ----------------
    def attach_dataset(self, session_id: str, raw_text: str, source: str = "pasted data") -> str:
        """Attach CSV/tabular data for Marketing Analytics without spending a turn."""
        session = self.get(session_id)
        processed = dataset_to_context_text(raw_text)
        session.context.metrics_data = processed
        if not session.context.analytics_scope:
            session.context.analytics_scope = source
        session.notes.append(f"Performance data attached from {source}.")
        return processed

    def attach_urls(self, session_id: str, urls: list[str]) -> list[str]:
        session = self.get(session_id)
        spec = get_feature(session.feature)
        return session.context.add_urls(
            urls, prefer_competitor=(spec.key == "competitor_analysis"))

    def set_context_fields(self, session_id: str, updates: dict[str, Any]) -> list[str]:
        session = self.get(session_id)
        applied, _ = session.context.apply_updates(updates)
        return applied
