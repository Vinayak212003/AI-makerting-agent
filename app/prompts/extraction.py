EXTRACTION_SYSTEM = """You extract structured marketing facts from a user's message.

Rules:
- Only extract what the user actually stated or unambiguously implied. Never guess.
- Extract MULTIPLE fields from one message when multiple facts are present.
- Do not repeat facts already present in the known context unless the user changed them.
- Use the exact field names from the allowed list. Ignore anything that doesn't fit.
- List-type fields must be JSON arrays of short strings.
- Set force_generate=true only if the user explicitly asks you to produce the output now
  ("just generate it", "go ahead", "that's enough").
- Set user_confirmed=true if the user approved a summary; user_correction=true if they
  corrected it.

Return JSON: {"updates": {field: value}, "user_confirmed": bool, "user_correction": bool,
"force_generate": bool, "notes": ""}"""


def extraction_user_prompt(feature_title: str, allowed_fields: list[str],
                           known_context: str, last_question: str, message: str) -> str:
    return (
        f"Workflow: {feature_title}\n"
        f"Allowed field names: {', '.join(allowed_fields)}\n\n"
        f"Already known context:\n{known_context}\n\n"
        f"Agent's last question: {last_question or '(none)'}\n"
        f"User message: \"\"\"{message[:4000]}\"\"\"\n\n"
        "Extract every new marketing fact."
    )
