"""Streamlit UI — a guided marketing workflow, deliberately not a free chat window."""
from __future__ import annotations

import streamlit as st

from app.config import get_settings
from app.features.registry import get_feature, list_features
from app.models.session import Status
from app.services.csv_utils import summarize_dataset
from app.services.session_manager import SessionManager

STATUS_COLORS = {
    Status.START.value: "🟡", Status.COLLECTING_CONTEXT.value: "🟡",
    Status.READY_TO_GENERATE.value: "🟠", Status.GENERATING.value: "🟠",
    Status.QUALITY_CHECK.value: "🟠", Status.COMPLETED.value: "🟢",
    Status.REDIRECT_REQUIRED.value: "🔵", Status.ERROR.value: "🔴",
}


def boot() -> SessionManager:
    if "manager" not in st.session_state:
        st.session_state.manager = SessionManager()
    if "session_id" not in st.session_state:
        st.session_state.session_id = None
    if "refine_open" not in st.session_state:
        st.session_state.refine_open = False
    return st.session_state.manager


def home(manager: SessionManager) -> None:
    settings = get_settings()
    st.title("🚀 AI Marketing Agent")
    st.caption("A guided marketing specialist — six workflows, max 8 turns each, "
               "marketing only.")

    for warning in settings.warnings():
        st.warning(warning, icon="⚠️")

    st.subheader("Choose a Marketing Workflow")
    specs = list_features()
    for row in (specs[:3], specs[3:]):
        for column, spec in zip(st.columns(3), row):
            with column:
                with st.container(border=True):
                    st.markdown(f"### {spec.icon} {spec.title}")
                    st.caption(spec.tagline)
                    st.write(spec.description)
                    if st.button("Start", key=f"start_{spec.key}", use_container_width=True,
                                 type="primary"):
                        session = manager.start_session(spec.key)
                        st.session_state.session_id = session.session_id
                        st.rerun()

    with st.expander("How this works"):
        st.markdown(
            "- **Guided, not open-ended.** Each workflow asks only what it needs.\n"
            "- **8-turn budget.** The agent generates as soon as it has enough context.\n"
            "- **Marketing scope guard.** Off-topic questions get redirected, not answered.\n"
            "- **Feature locking.** A session stays inside the workflow you picked.\n"
            "- **No execution.** It plans, writes, analyzes and recommends — it never "
            "publishes, sends or spends.")


def sidebar(manager: SessionManager, session) -> None:
    spec = get_feature(session.feature)
    with st.sidebar:
        st.markdown(f"## {spec.icon} {spec.title}")
        progress = min(session.turn_count / session.max_turns, 1.0)
        st.progress(progress, text=f"Marketing Workflow Progress: "
                                   f"{session.turn_count}/{session.max_turns}")
        st.markdown(f"**Status:** {STATUS_COLORS.get(session.status, '⚪')} `{session.status}`")
        st.caption(f"Session `{session.session_id}` · turns left: {session.turns_left} · "
                   f"AI calls: {session.llm_calls}")

        if spec.key == "marketing_analytics":
            st.divider()
            st.markdown("### 📊 Performance data")
            upload = st.file_uploader("Upload CSV", type=["csv", "txt"], key="csv_upload")
            pasted = st.text_area("…or paste rows / metrics", height=140, key="paste_data")
            if st.button("Attach data", use_container_width=True):
                raw = ""
                source = "pasted data"
                if upload is not None:
                    raw = upload.getvalue().decode("utf-8", errors="replace")
                    source = f"CSV upload ({upload.name})"
                elif pasted.strip():
                    raw = pasted
                if raw.strip():
                    manager.attach_dataset(session.session_id, raw, source)
                    summary = summarize_dataset(raw)
                    st.success(f"Attached {summary['row_count']} row(s).")
                    for warning in summary["warnings"][:4]:
                        st.caption(f"⚠️ {warning}")
                    if summary["derived_metrics"]:
                        st.caption("Derived: " + ", ".join(
                            f"{k}={v}" for k, v in summary["derived_metrics"].items()))
                else:
                    st.error("Add a CSV or paste some metrics first.")

        if spec.uses_web:
            st.divider()
            st.markdown("### 🌐 Pages to analyze")
            urls = st.text_area("One URL per line", height=100, key="urls_input")
            if st.button("Attach URLs", use_container_width=True):
                added = manager.attach_urls(
                    session.session_id, [u for u in urls.splitlines() if u.strip()])
                st.success(f"Added {len(added)} URL(s)." if added else "No new URLs added.")
            if not get_settings().has_firecrawl_key:
                st.caption("No FIRECRAWL_API_KEY — pages can't be read; analysis stays "
                           "inference-based.")

        st.divider()
        st.markdown("### Captured marketing context")
        lines = spec.summary_lines(session.context)
        st.markdown("\n".join(lines) if lines else "_Nothing captured yet._")
        missing = spec.missing_required(session.context)
        if missing:
            st.caption("Still needed: " + ", ".join(spec.labels(missing)))

        st.divider()
        if st.button("🔄 Start New Marketing Task", use_container_width=True):
            st.session_state.session_id = None
            st.rerun()
        switch = st.selectbox("Switch Marketing Feature",
                              ["—"] + [f"{s.icon} {s.title}" for s in list_features()])
        if switch != "—" and st.button("Switch (keep context)", use_container_width=True):
            target = next(s.key for s in list_features() if s.title in switch)
            new_session = manager.start_session(target, carry_context_from=session.session_id)
            st.session_state.session_id = new_session.session_id
            st.rerun()


def workspace(manager: SessionManager) -> None:
    session = manager.get(st.session_state.session_id)
    spec = get_feature(session.feature)
    sidebar(manager, session)

    st.title(f"{spec.icon} {spec.title}")
    st.caption(f"Guided workflow · Turn {session.turn_count} / {session.max_turns} · "
               f"{spec.tagline}")

    for message in session.transcript:
        if message.role == "system":
            continue
        with st.chat_message("assistant" if message.role == "assistant" else "user"):
            if message.kind == "redirect":
                st.warning(message.content, icon="🚧")
            elif message.kind == "error":
                st.error(message.content, icon="⚠️")
            else:
                st.markdown(message.content)

    if session.final_markdown:
        st.divider()
        st.subheader("📄 Final Marketing Output")
        with st.container(border=True):
            st.markdown(session.final_markdown)
        st.download_button("⬇️ Download as Markdown", session.final_markdown,
                           file_name=f"{spec.key}_{session.session_id}.md",
                           mime="text/markdown")
        if session.quality:
            with st.expander("Quality check details"):
                st.json(session.quality)

    if session.is_completed:
        st.divider()
        st.success("**Marketing task completed.**", icon="✅")
        c1, c2, c3 = st.columns(3)
        if c1.button("♻️ Regenerate", use_container_width=True):
            with st.spinner("Regenerating…"):
                manager.regenerate(session.session_id)
            st.rerun()
        if c2.button("✏️ Refine", use_container_width=True):
            st.session_state.refine_open = not st.session_state.refine_open
        if c3.button("🆕 Start New Task", use_container_width=True):
            st.session_state.session_id = None
            st.rerun()

        if st.session_state.refine_open:
            with st.form("refine_form"):
                instruction = st.text_area(
                    "What should change? (one focused instruction)",
                    placeholder="Make the tone bolder and add a 14-day timeline.")
                if st.form_submit_button("Apply refinement") and instruction.strip():
                    with st.spinner("Refining…"):
                        manager.refine(session.session_id, instruction.strip())
                    st.session_state.refine_open = False
                    st.rerun()
        return

    if session.turns_left <= 1:
        st.info("Turn budget almost used — the next step produces your deliverable.", icon="⏳")

    prompt = st.chat_input(f"Answer to continue your {spec.title.lower()} workflow…")
    if prompt:
        with st.spinner("Working…"):
            manager.send_message(session.session_id, prompt)
        st.rerun()

    if not session.missing_required and not session.is_completed:
        if st.button("⚡ Generate now with what you have"):
            with st.spinner("Generating…"):
                manager.force_generate(session.session_id)
            st.rerun()


def main() -> None:
    st.set_page_config(page_title="AI Marketing Agent", page_icon="🚀", layout="wide")
    manager = boot()
    if st.session_state.session_id and st.session_state.session_id in manager.sessions:
        workspace(manager)
    else:
        home(manager)


main()
