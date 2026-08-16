"""Entry point: config check, Streamlit launcher, and a no-key CLI demo."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from app.config import get_settings
from app.features.registry import list_features


def cmd_check() -> int:
    settings = get_settings()
    print("AI Marketing Agent — configuration\n" + "-" * 42)
    for line in settings.startup_report():
        print("  " + line)
    print("\nFeatures:")
    for spec in list_features():
        print(f"  {spec.icon} {spec.title:22s} {spec.tagline}")
    warnings = settings.warnings()
    if warnings:
        print("\nWarnings:")
        for warning in warnings:
            print("  ! " + warning)
    print("\nConfiguration OK." if settings.llm_enabled else
          "\nSet OPENROUTER_API_KEY or MOCK_LLM=true before running.")
    return 0


def cmd_ui() -> int:
    app_path = Path(__file__).resolve().parent / "ui" / "streamlit_app.py"
    return subprocess.call([sys.executable, "-m", "streamlit", "run", str(app_path)])


def cmd_demo(feature: str = "campaign_planner") -> int:
    """Scripted end-to-end run — works offline with MOCK_LLM=true."""
    from app.services.session_manager import SessionManager

    manager = SessionManager()
    session = manager.start_session(feature)
    print(f"\n[assistant] {session.transcript[-1].content}\n")

    script = [
        "What is the weather today?",                       # scope guard → redirect
        "We're launching an AI CRM for early-stage SaaS companies in the US and want to "
        "generate leads on LinkedIn over the next 30 days.",
        "Budget is $10k and our differentiator is 5-minute setup.",
        "Looks good, generate it.",
    ]
    for text in script:
        print(f"[user] {text}")
        result = manager.send_message(session.session_id, text)
        print(f"[assistant] ({result['status']} · turn {result['turn_count']}/"
              f"{result['max_turns']}) {result['assistant_message']}\n")
        if result["status"] == "COMPLETED":
            break

    final = manager.get(session.session_id)
    print("=" * 60)
    print(final.final_markdown[:2500] or "(no output produced)")
    print("=" * 60)
    print(f"Turns used: {final.turn_count}/{final.max_turns} · "
          f"LLM calls: {final.llm_calls} · status: {final.status}")
    return 0


def main() -> int:
    command = sys.argv[1] if len(sys.argv) > 1 else "ui"
    if command == "check":
        return cmd_check()
    if command == "demo":
        return cmd_demo(sys.argv[2] if len(sys.argv) > 2 else "campaign_planner")
    if command == "ui":
        return cmd_ui()
    print("Usage: python -m app.main [check|ui|demo <feature>]")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
