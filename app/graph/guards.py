"""Marketing Scope Guard + feature locking. Cheap heuristics first, LLM only if unsure."""
from __future__ import annotations

import logging
import re

from app.features.registry import FEATURES, get_feature
from app.models.extraction import ScopeDecision
from app.models.session import Session
from app.prompts.scope_guard import SCOPE_SYSTEM, scope_user_prompt
from app.services.deps import Deps
from app.services.llm import LLMError

logger = logging.getLogger(__name__)

MARKETING_TERMS = {
    "marketing", "campaign", "brand", "branding", "positioning", "audience", "persona",
    "icp", "segment", "funnel", "tofu", "mofu", "bofu", "awareness", "consideration",
    "conversion", "lead", "leads", "mql", "sql", "cta", "content", "blog", "article",
    "post", "caption", "copy", "copywriting", "headline", "landing page", "ad", "ads",
    "advertising", "creative", "seo", "keyword", "keywords", "serp", "ranking", "backlink",
    "meta description", "search intent", "organic", "email", "newsletter", "sequence",
    "nurture", "subject line", "open rate", "drip", "analytics", "metrics", "kpi", "ctr",
    "cpl", "cac", "roas", "roi", "impressions", "clicks", "engagement", "attribution",
    "competitor", "competitors", "competitive", "market", "offer", "promotion", "pricing page",
    "product launch", "launch", "value proposition", "messaging", "tone of voice", "customer",
    "b2b", "b2c", "saas", "linkedin", "instagram", "facebook", "tiktok", "youtube", "x.com",
    "google ads", "budget", "channel", "channels", "webinar", "lead magnet", "crm",
    "retargeting", "outreach", "growth", "acquisition", "retention", "churn", "trial",
    "signup", "sign-ups", "demo", "pipeline", "sales", "revenue", "traffic", "website",
}

OFF_TOPIC_PATTERNS = [
    r"\bweather\b", r"\bforecast\b", r"\btemperature outside\b",
    r"\bwrite (me )?(a |some )?(python|java|c\+\+|javascript|sql|bash|html)\b",
    r"\bcode\b(?!.*\b(coupon|promo|discount)\b)", r"\bdebug\b", r"\bstack trace\b",
    r"\balgorithm\b", r"\bleetcode\b", r"\bwhat is python\b", r"\bprogramming\b",
    r"\brecipe\b", r"\bcook\b", r"\bmovie\b", r"\bfootball\b", r"\bcricket score\b",
    r"\bhoroscope\b", r"\bjoke\b", r"\bpoem about\b", r"\bhomework\b", r"\bhistory of rome\b",
    r"\bcapital of\b", r"\btranslate .* to (french|spanish|german|hindi)\b",
    r"\bmedical\b", r"\bdiagnos", r"\bstock (price|tips)\b", r"\bcrypto\b",
    r"\bbook (a )?(flight|hotel)\b", r"\bwho (is|was) the president\b",
    r"\bmeaning of life\b", r"\btell me about yourself\b", r"\bwhat model are you\b",
]

GREETING_PATTERNS = [
    r"^\s*(hi|hey|hello|yo|hiya|good (morning|afternoon|evening))\b[\s!.,]*$",
    r"^\s*how are you\b.*$", r"^\s*what'?s up\b.*$", r"^\s*(thanks|thank you|ok|okay)\s*$",
]

CONFIRM_PATTERNS = [
    r"^\s*(yes|yep|yeah|correct|right|looks good|sounds good|that'?s right|perfect|"
    r"all good|confirmed|go ahead|proceed|generate|do it|lgtm)\b",
]

SWITCH_PATTERNS = [
    r"\b(switch|change|move) to\b", r"\b(instead|now) (do|create|write|make|generate|build)\b",
    r"\bcan you also\b", r"\bforget (this|that)\b", r"\bnew task\b", r"\bstart over with\b",
]

FEATURE_TRIGGERS: dict[str, list[str]] = {
    "campaign_planner": ["campaign plan", "plan a campaign", "campaign strategy",
                         "go-to-market plan", "launch plan"],
    "content_generator": ["linkedin post", "instagram caption", "blog post", "write content",
                          "ad copy", "carousel", "video script", "landing page copy",
                          "product description"],
    "seo_generator": ["seo", "keyword research", "meta description", "rank on google",
                      "search intent", "on-page"],
    "email_generator": ["email sequence", "welcome email", "newsletter", "nurture sequence",
                        "subject line", "drip campaign", "write an email"],
    "marketing_analytics": ["analyze my metrics", "performance report", "analyze this data",
                            "why did my ctr", "campaign performance", "analytics report"],
    "competitor_analysis": ["competitor analysis", "analyze competitors", "competitive analysis",
                            "compare us to", "competitor research"],
}

URL_RE = re.compile(r"https?://[^\s<>\"']+|(?<![\w@.])(?:www\.)[^\s<>\"']+", re.IGNORECASE)


def extract_urls(text: str) -> list[str]:
    return [m.group(0).rstrip(".,);:") for m in URL_RE.finditer(text or "")]


def _matches(patterns: list[str], text: str) -> bool:
    return any(re.search(p, text) for p in patterns)


def _marketing_hits(text: str) -> int:
    return sum(1 for term in MARKETING_TERMS if term in text)


def detect_feature_switch(text: str, current_feature: str) -> str:
    """Return another feature key only when the user clearly asks to switch workflows."""
    lowered = (text or "").lower()
    if len(lowered.split()) < 3:
        return ""
    for key, triggers in FEATURE_TRIGGERS.items():
        if key == current_feature:
            continue
        if any(t in lowered for t in triggers):
            # Require an explicit switch intent, or a request verb aimed at the other feature.
            if _matches(SWITCH_PATTERNS, lowered) or re.search(
                    r"\b(write|create|generate|build|make|do|need|want|give me)\b", lowered):
                return key
    return ""


def heuristic_scope(text: str, session: Session) -> ScopeDecision | None:
    """Return a decision when we can be confident without spending an LLM call."""
    raw = (text or "").strip()
    lowered = raw.lower()
    if not raw:
        return ScopeDecision(on_topic=False, kind="greeting", reason="empty message")

    if extract_urls(raw):
        return ScopeDecision(on_topic=True, kind="marketing", reason="contains a URL")

    if _matches(CONFIRM_PATTERNS, lowered) and len(lowered.split()) <= 8:
        return ScopeDecision(on_topic=True, kind="confirmation", reason="confirmation phrase")

    hits = _marketing_hits(lowered)
    off_topic = _matches(OFF_TOPIC_PATTERNS, lowered)

    if off_topic and hits == 0:
        return ScopeDecision(on_topic=False, kind="off_topic", reason="off-topic pattern")

    if _matches(GREETING_PATTERNS, lowered) and hits == 0:
        return ScopeDecision(on_topic=False, kind="greeting", reason="pure greeting")

    if hits >= 1:
        return ScopeDecision(on_topic=True, kind="marketing", reason="marketing vocabulary")

    # Short replies during an active interview are almost always answers to our question.
    if session.status in {"COLLECTING_CONTEXT", "START"} and len(lowered.split()) <= 25 \
            and not off_topic:
        return ScopeDecision(on_topic=True, kind="marketing", reason="answer to agent question")

    if off_topic:
        return ScopeDecision(on_topic=False, kind="off_topic", reason="off-topic pattern")

    return None  # genuinely ambiguous → ask the LLM


def classify_scope(text: str, session: Session, deps: Deps) -> ScopeDecision:
    decision = heuristic_scope(text, session)
    if decision is not None:
        return decision

    spec = get_feature(session.feature)
    last_question = ""
    for message in reversed(session.transcript):
        if message.role == "assistant":
            last_question = message.content
            break
    try:
        result = deps.call_json(
            [{"role": "system", "content": SCOPE_SYSTEM},
             {"role": "user", "content": scope_user_prompt(spec.title, last_question, text)}],
            ScopeDecision, purpose="scope_guard", temperature=0.0, max_tokens=200,
        )
        if result.requested_feature and result.requested_feature not in FEATURES:
            result.requested_feature = ""
        return result
    except LLMError as exc:
        logger.warning("Scope guard LLM failed (%s) — defaulting to on-topic.", type(exc).__name__)
        return ScopeDecision(on_topic=True, kind="marketing", reason="guard fallback")
