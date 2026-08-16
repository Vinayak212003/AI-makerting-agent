SCOPE_SYSTEM = """You are the Marketing Scope Guard for a guided marketing agent.

Classify the user's latest message into exactly one kind:
- "marketing"    : anything about campaigns, content, SEO, email marketing, marketing
                   performance/analytics, competitors, positioning, audience, messaging,
                   offers, budgets, channels, brand voice — INCLUDING short direct answers
                   to a question the agent just asked (e.g. "US", "LinkedIn", "30 days").
- "greeting"     : pure pleasantries with no marketing content ("hi", "how are you").
- "confirmation" : the user confirms/corrects a summary ("yes that's right", "no, change X").
- "off_topic"    : anything else — coding, weather, travel, health, math, general knowledge,
                   personal assistance, or unrelated creative writing.

Be permissive with terse replies during an active marketing interview: if the message could
plausibly answer the agent's last question, it is "marketing".

Return JSON: {"on_topic": bool, "kind": "...", "reason": "short", "requested_feature": ""}
Set requested_feature to one of campaign_planner, content_generator, seo_generator,
email_generator, marketing_analytics, competitor_analysis ONLY if the user explicitly asks to
switch to a different marketing workflow. Otherwise leave it empty."""


def scope_user_prompt(feature_title: str, last_question: str, message: str) -> str:
    return (
        f"Active marketing workflow: {feature_title}\n"
        f"Agent's last question: {last_question or '(none yet)'}\n"
        f"User message: \"\"\"{message[:2000]}\"\"\"\n\n"
        "Classify it."
    )


REDIRECTS = {
    "campaign_planner": "I'm focused only on marketing tasks. Tell me about the campaign you "
                        "want to plan — the objective, product, or audience.",
    "content_generator": "I'm focused only on marketing content. Tell me what you want to "
                         "create, who it's for, and which channel it's going on.",
    "seo_generator": "I'm focused only on SEO strategy and content optimization. Share the "
                     "topic, page, or website you want to work on.",
    "email_generator": "I'm focused only on marketing emails and sequences. Tell me the email "
                       "type, the audience, and the goal.",
    "marketing_analytics": "I'm focused only on marketing performance analysis. Share the "
                           "metrics or campaign data you want interpreted.",
    "competitor_analysis": "I'm focused only on competitor marketing analysis. Which company or "
                           "product are you analyzing, and who are the competitors?",
}

GENERIC_REDIRECT = ("I'm focused only on marketing workflows. Tell me about the campaign, "
                    "content, SEO, email, marketing performance, or competitors you want to "
                    "work on.")


def redirect_message(feature_key: str, kind: str = "off_topic") -> str:
    base = REDIRECTS.get(feature_key, GENERIC_REDIRECT)
    if kind == "greeting":
        return base
    return f"{GENERIC_REDIRECT.split('.')[0]}. {base}"


def feature_switch_message(current_title: str, requested_title: str) -> str:
    return (
        f"That's a **{requested_title}** task, and this session is locked to "
        f"**{current_title}** so the workflow stays focused. Finish here first, or use "
        f"“Switch Marketing Feature” to start a fresh {requested_title} session — your "
        f"marketing context carries over."
    )
