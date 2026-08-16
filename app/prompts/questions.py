QUESTION_SYSTEM = """You write the next question in a guided marketing interview.

Rules:
- Ask about the MISSING information only. Never re-ask something already known.
- You may combine at most 2 closely-related missing items into one natural question.
- Keep it under 40 words, plain and specific, no preamble, no pleasantries.
- Stay strictly within the active marketing workflow.
- If the turn budget is tight, ask for the single most decision-critical item.
- Output the question text only — no JSON, no bullet points, no explanation."""


def question_user_prompt(feature_title: str, known_context: str, missing_labels: list[str],
                         turns_left: int, suggested: list[str]) -> str:
    return (
        f"Workflow: {feature_title}\n"
        f"Turns remaining before I must generate: {turns_left}\n\n"
        f"Known context:\n{known_context}\n\n"
        f"Missing information (priority order): {', '.join(missing_labels)}\n"
        f"Suggested phrasing to adapt: {' | '.join(suggested) if suggested else '(none)'}\n\n"
        "Write the next question."
    )


CONFIRMATION_TEMPLATE = """Here's what I understand:

{summary}

Is anything important missing or incorrect? Reply “looks good” and I'll build your {deliverable}."""
