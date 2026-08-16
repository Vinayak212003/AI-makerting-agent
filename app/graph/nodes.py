"""All LangGraph nodes. Every node is defensive: failures degrade, never crash the app."""
from __future__ import annotations

import logging

from app.features.base import build_generation_messages
from app.features.registry import get_feature, title_of
from app.graph.guards import classify_scope, detect_feature_switch, extract_urls
from app.graph.state import AgentState, mark
from app.models.common import RawOutput
from app.models.extraction import ExtractionResult
from app.models.quality import QualityReport
from app.models.session import Session, Status
from app.prompts.extraction import EXTRACTION_SYSTEM, extraction_user_prompt
from app.prompts.questions import CONFIRMATION_TEMPLATE, QUESTION_SYSTEM, question_user_prompt
from app.prompts.quality import QUALITY_SYSTEM, quality_user_prompt
from app.prompts.scope_guard import feature_switch_message, redirect_message
from app.services.csv_utils import dataset_to_context_text
from app.services.deps import Deps
from app.services.llm import LLMError, StructuredOutputError

logger = logging.getLogger(__name__)


def _reply(state: AgentState, session: Session, text: str, kind: str,
           consume_turn: bool = True) -> AgentState:
    """Emit an assistant message and (optionally) consume one conversational turn."""
    if consume_turn and session.turn_count < session.max_turns:
        session.turn_count += 1
    session.add_message("assistant", text, kind=kind)
    state["assistant_message"] = text
    state["message_kind"] = kind
    state["turn_consumed"] = consume_turn
    return state


# ----------------------------------------------------------------------
def make_nodes(deps: Deps) -> dict:
    """Bind the dependency container to every node function."""

    # ---------------- scope guard ----------------
    def scope_guard(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "scope_guard")
        session: Session = state["session"]
        message = state.get("user_message", "")

        if state.get("action") in {"regenerate", "refine"}:
            state["route"] = "continue"
            return state

        session.add_message("user", message)
        decision = classify_scope(message, session, deps)
        state["scope_kind"] = decision.kind
        state["requested_feature"] = decision.requested_feature or ""

        if not decision.on_topic:
            session.off_topic_count += 1
            state["route"] = "redirect"
        else:
            state["route"] = "continue"
        return state

    def redirect(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "redirect")
        session: Session = state["session"]
        requested = state.get("requested_feature") or ""
        previous_status = session.status

        if requested:
            text = feature_switch_message(title_of(session.feature), title_of(requested))
        else:
            text = redirect_message(session.feature, state.get("scope_kind", "off_topic"))

        session.status = Status.REDIRECT_REQUIRED.value
        # A redirect does NOT consume the marketing turn budget — off-topic messages
        # must never burn the user's 8 productive turns.
        _reply(state, session, text, kind="redirect", consume_turn=False)
        session.status = (previous_status if previous_status != Status.START.value
                          else Status.COLLECTING_CONTEXT.value)
        return state

    # ---------------- feature router ----------------
    def feature_router(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "feature_router")
        session: Session = state["session"]
        try:
            get_feature(session.feature)
        except KeyError as exc:
            state["error"] = str(exc)
            state["route"] = "error"
            return state

        requested = state.get("requested_feature") or detect_feature_switch(
            state.get("user_message", ""), session.feature)
        if requested and requested != session.feature and state.get("action") == "message":
            state["requested_feature"] = requested
            state["route"] = "redirect"
            return state
        state["route"] = "continue"
        return state

    # ---------------- load context ----------------
    def load_context(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "load_context")
        session: Session = state["session"]
        spec = get_feature(session.feature)
        if session.status in {Status.START.value, Status.REDIRECT_REQUIRED.value}:
            session.status = Status.COLLECTING_CONTEXT.value

        # Cheap deterministic capture that never needs a model call.
        urls = extract_urls(state.get("user_message", ""))
        if urls:
            session.context.add_urls(urls, prefer_competitor=(spec.key == "competitor_analysis"))
        if spec.key == "marketing_analytics" and session.context.metrics_data:
            session.context.metrics_data = dataset_to_context_text(session.context.metrics_data)
        return state

    # ---------------- extraction ----------------
    def extract_information(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "extract_information")
        session: Session = state["session"]
        spec = get_feature(session.feature)
        message = state.get("user_message", "")

        if state.get("action") in {"regenerate", "refine"} or not message.strip():
            return state

        last_question = ""
        for msg in reversed(session.transcript[:-1]):
            if msg.role == "assistant":
                last_question = msg.content
                break

        try:
            extraction = deps.call_json(
                [{"role": "system", "content": EXTRACTION_SYSTEM},
                 {"role": "user", "content": extraction_user_prompt(
                     spec.title, list(spec.prompt_fields),
                     spec.context_block(session.context), last_question, message)}],
                ExtractionResult, purpose="extraction", temperature=0.0, max_tokens=900,
            )
        except LLMError as exc:
            logger.warning("Extraction failed: %s", type(exc).__name__)
            session.notes.append("Structured extraction unavailable for one message.")
            extraction = ExtractionResult(updates={"extra_notes": message[:500]})

        applied, ignored = session.context.apply_updates(extraction.updates)
        if ignored:
            logger.debug("Ignored unknown extraction keys: %s", ignored[:5])

        # If nothing structured came back but the user clearly answered a question,
        # keep the raw answer so it is never lost.
        if not applied and message.strip() and not extraction.user_confirmed:
            gaps = spec.next_missing(session.context, limit=1)
            if gaps and len(message.split()) <= 60:
                session.context.apply_updates({gaps[0]: message.strip()})
            else:
                current = session.context.extra_notes
                session.context.extra_notes = (current + "\n" + message.strip()).strip()[:2000]

        state["user_confirmed"] = extraction.user_confirmed
        state["force_generate"] = extraction.force_generate
        if extraction.user_confirmed and session.awaiting_confirmation:
            session.awaiting_confirmation = False
        return state

    # ---------------- validation ----------------
    def validate_required_fields(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "validate_required_fields")
        session: Session = state["session"]
        spec = get_feature(session.feature)
        session.missing_required = spec.missing_required(session.context)

        if state.get("action") in {"regenerate", "refine"} or state.get("force_generate"):
            state["route"] = "ready"
        elif not session.missing_required:
            state["route"] = "ready"
        else:
            state["route"] = "missing"
        return state

    # ---------------- turn budget ----------------
    def turn_budget_check(state: AgentState) -> AgentState:
        """Enforces the hard 8-turn ceiling and decides ask vs confirm vs generate."""
        state["trace"] = mark(state, "turn_budget_check")
        session: Session = state["session"]
        spec = get_feature(session.feature)
        ready = state.get("route") == "ready"
        # One turn must always remain for the deliverable itself.
        turns_for_questions = session.max_turns - session.turn_count - 1

        if state.get("action") in {"regenerate", "refine"} or state.get("force_generate"):
            state["route"] = "generate"
        elif turns_for_questions <= 0:
            session.notes.append("Turn budget reached — generated from available context.")
            state["route"] = "generate"
        elif ready:
            if session.confirmation_shown or state.get("user_confirmed") or turns_for_questions <= 1:
                state["route"] = "generate"
            else:
                state["route"] = "confirm"
        else:
            state["route"] = "ask"
        state["turns_for_questions"] = turns_for_questions
        session.status = (Status.READY_TO_GENERATE.value if state["route"] == "generate"
                          else Status.COLLECTING_CONTEXT.value)
        _ = spec  # spec kept for readability/extension
        return state

    # ---------------- ask next question ----------------
    def ask_next_question(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "ask_next_question")
        session: Session = state["session"]
        spec = get_feature(session.feature)
        gaps = spec.next_missing(session.context, limit=2)
        fallback = spec.fallback_question(session.context)

        question = fallback
        if gaps and deps.settings.llm_enabled:
            try:
                question = deps.call_text(
                    [{"role": "system", "content": QUESTION_SYSTEM},
                     {"role": "user", "content": question_user_prompt(
                         spec.title, spec.context_block(session.context),
                         spec.labels(gaps), max(0, state.get("turns_for_questions", 1)),
                         [spec.questions[g] for g in gaps if g in spec.questions])}],
                    purpose="next_question", temperature=0.3, max_tokens=120,
                ).strip().strip('"')
            except LLMError as exc:
                logger.warning("Question generation failed (%s) — using scripted question.",
                               type(exc).__name__)
                question = fallback
        if not question:
            question = fallback

        session.status = Status.COLLECTING_CONTEXT.value
        return _reply(state, session, question, kind="question")

    # ---------------- confirmation ----------------
    def confirmation(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "confirmation")
        session: Session = state["session"]
        spec = get_feature(session.feature)
        summary = "\n".join(spec.summary_lines(session.context)) or "- (no details captured yet)"
        text = CONFIRMATION_TEMPLATE.format(summary=summary, deliverable=spec.deliverable)
        session.awaiting_confirmation = True
        session.confirmation_shown = True
        session.status = Status.READY_TO_GENERATE.value
        return _reply(state, session, text, kind="confirmation")

    # ---------------- web research ----------------
    def web_research(state: AgentState) -> AgentState:
        """Firecrawl runs here and ONLY here — right before generation, once per URL."""
        state["trace"] = mark(state, "web_research")
        session: Session = state["session"]
        spec = get_feature(session.feature)

        urls = spec.urls_to_fetch(session)
        if not urls:
            return state
        if not deps.web_enabled:
            session.notes.append(
                "Web retrieval is unavailable (no Firecrawl key) — analysis is inference-based.")
            return state

        for doc in deps.fetch_pages(urls[:deps.settings.max_web_pages_per_session]):
            session.web_documents.append(doc.to_dict())
            session.fetched_urls.append(doc.url)
            if not doc.ok:
                session.notes.append(f"Could not read {doc.url}: {doc.error}")
        return state

    # ---------------- generation ----------------
    def generate_output(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "generate_output")
        session: Session = state["session"]
        spec = get_feature(session.feature)
        session.status = Status.GENERATING.value

        messages = build_generation_messages(spec, session, state.get("refine_instruction", ""))
        try:
            result = deps.call_json(messages, spec.output_model, purpose=f"generate:{spec.key}",
                                    temperature=0.5, max_tokens=4000)
            markdown = result.to_markdown()  # type: ignore[attr-defined]
            session.final_output = {"feature": spec.key, "markdown": markdown,
                                    "data": result.model_dump()}
            state["route"] = "ok"
        except StructuredOutputError as exc:
            logger.warning("Structured generation failed, falling back to prose: %s", exc)
            try:
                prose_messages = list(messages)
                prose_messages[-1] = {
                    "role": "user",
                    "content": prose_messages[-1]["content"].split(
                        "Return a single JSON object")[0]
                    + "Write the deliverable as clean, well-structured Markdown with clear "
                      "headings. End with an 'Assumptions' section.",
                }
                text = deps.call_text(prose_messages, purpose=f"generate_prose:{spec.key}",
                                      temperature=0.5, max_tokens=3500)
                raw = RawOutput(title=spec.deliverable.title(), markdown_body=text,
                                assumptions=["Structured formatting was unavailable; this is a "
                                             "prose fallback of the same deliverable."])
                session.final_output = {"feature": spec.key, "markdown": raw.to_markdown(),
                                        "data": raw.model_dump()}
                state["route"] = "ok"
            except LLMError as inner:
                state["error"] = str(inner)
                state["route"] = "error"
        except LLMError as exc:
            state["error"] = str(exc)
            state["route"] = "error"
        return state

    # ---------------- quality check ----------------
    def quality_check(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "quality_check")
        session: Session = state["session"]
        spec = get_feature(session.feature)
        session.status = Status.QUALITY_CHECK.value

        if not deps.settings.enable_quality_check:
            state["route"] = "pass"
            return state

        had_web = any(d.get("ok") for d in session.web_documents)
        try:
            report = deps.call_json(
                [{"role": "system", "content": QUALITY_SYSTEM},
                 {"role": "user", "content": quality_user_prompt(
                     spec.title, session.context.primary_goal or session.context.seo_focus,
                     spec.context_block(session.context), session.final_markdown, had_web)}],
                QualityReport, purpose="quality_check", temperature=0.0, max_tokens=900,
            )
        except LLMError as exc:
            logger.warning("Quality check unavailable: %s", type(exc).__name__)
            report = QualityReport(passed=True, score=70,
                                   issues=["Automated quality check could not run."])

        session.quality = report.model_dump()
        turns_left_for_fix = session.max_turns - session.turn_count - 1
        if report.passed or session.quality_retries >= 1 or turns_left_for_fix <= 0:
            state["route"] = "pass"
            if not report.passed:
                session.notes.append(
                    "Quality check flagged issues but no turns remained — the deliverable is "
                    "published with explicit assumptions.")
        else:
            session.quality_retries += 1
            state["route"] = "clarify"
        return state

    def clarify(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "clarify")
        session: Session = state["session"]
        report = QualityReport.model_validate(session.quality or {})
        question = report.targeted_question or (
            "One thing would sharpen this: " +
            (report.missing_critical[0] if report.missing_critical else
             "can you confirm the audience and the primary goal?"))
        session.status = Status.COLLECTING_CONTEXT.value
        return _reply(state, session, question, kind="question")

    # ---------------- completion ----------------
    def completed(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "completed")
        session: Session = state["session"]
        spec = get_feature(session.feature)
        session.status = Status.COMPLETED.value
        session.awaiting_confirmation = False

        notes = ""
        if session.notes:
            unique = list(dict.fromkeys(session.notes))[-3:]
            notes = "\n\n_Notes: " + " ".join(unique) + "_"
        text = (f"**Marketing task completed.** Your {spec.deliverable} is ready below."
                f"{notes}\n\nYou can **Regenerate**, **Refine**, **Start New Marketing Task** "
                f"or **Switch Marketing Feature**.")
        return _reply(state, session, text, kind="result",
                      consume_turn=state.get("action") == "message")

    def error(state: AgentState) -> AgentState:
        state["trace"] = mark(state, "error")
        session: Session = state["session"]
        detail = state.get("error") or "An unexpected problem occurred."
        session.errors.append(detail)
        session.status = Status.ERROR.value
        return _reply(state, session,
                      f"⚠️ {detail}\n\nNothing was lost — your marketing context is saved. "
                      f"Try again, or start a new session.",
                      kind="error", consume_turn=False)

    return {
        "scope_guard": scope_guard, "redirect": redirect, "feature_router": feature_router,
        "load_context": load_context, "extract_information": extract_information,
        "validate_required_fields": validate_required_fields,
        "turn_budget_check": turn_budget_check, "ask_next_question": ask_next_question,
        "confirmation": confirmation, "web_research": web_research,
        "generate_output": generate_output, "quality_check": quality_check,
        "clarify": clarify, "completed": completed, "error": error,
    }
