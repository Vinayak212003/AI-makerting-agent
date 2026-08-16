"""Feature specification + generation prompt composition shared by all six workflows."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Type

from pydantic import BaseModel

from app.models.context import LABELS, MarketingContext
from app.models.session import Session
from app.prompts import BASE_IDENTITY
from app.services.json_utils import schema_hint

MAX_WEB_CHARS_PER_DOC = 4500


@dataclass(frozen=True)
class FeatureSpec:
    key: str
    title: str
    icon: str
    tagline: str
    description: str
    deliverable: str
    system_prompt: str
    instructions: str
    output_model: Type[BaseModel]
    required_fields: tuple[str, ...]
    optional_fields: tuple[str, ...]
    questions: dict[str, str]
    opening_question: str
    uses_web: bool = False
    examples: tuple[str, ...] = field(default_factory=tuple)

    # ---------- context helpers ----------
    @property
    def prompt_fields(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(self.required_fields + self.optional_fields))

    def missing_required(self, ctx: MarketingContext) -> list[str]:
        return ctx.missing(self.required_fields)

    def is_ready(self, ctx: MarketingContext) -> bool:
        return not self.missing_required(ctx)

    def next_missing(self, ctx: MarketingContext, limit: int = 2) -> list[str]:
        """Required gaps first, then the highest-value optional gaps."""
        gaps = self.missing_required(ctx)
        if len(gaps) < limit:
            gaps += [f for f in ctx.missing(self.optional_fields) if f in self.questions]
        return gaps[:limit]

    def fallback_question(self, ctx: MarketingContext) -> str:
        for name in self.next_missing(ctx, limit=1):
            if name in self.questions:
                return self.questions[name]
        return self.opening_question

    def labels(self, names: list[str]) -> list[str]:
        return [LABELS.get(n, n.replace("_", " ")) for n in names]

    def context_block(self, ctx: MarketingContext) -> str:
        return ctx.as_prompt_block(self.prompt_fields)

    def summary_lines(self, ctx: MarketingContext) -> list[str]:
        return ctx.summary_lines(self.prompt_fields)

    # ---------- URLs ----------
    def urls_to_fetch(self, session: Session) -> list[str]:
        if not self.uses_web:
            return []
        return session.context.pending_urls(session.fetched_urls)


def web_evidence_block(session: Session) -> str:
    docs = [d for d in session.web_documents if d.get("ok")]
    if not docs:
        failures = [d for d in session.web_documents if not d.get("ok")]
        if failures:
            reasons = "; ".join(f"{d['url']}: {d.get('error', 'failed')}" for d in failures[:4])
            return ("NO RETRIEVED PAGE CONTENT. Retrieval failed for: " + reasons +
                    "\nTreat all web-related statements as inference, not observation.")
        return ("NO RETRIEVED PAGE CONTENT was available. Treat all web-related statements as "
                "inference, not observation.")
    blocks = []
    for doc in docs:
        body = (doc.get("markdown") or "")[:MAX_WEB_CHARS_PER_DOC]
        blocks.append(f"--- SOURCE: {doc['url']} ({doc.get('title') or 'untitled'}) ---\n{body}")
    return ("RETRIEVED PAGE CONTENT (this is OBSERVED evidence you may cite):\n\n"
            + "\n\n".join(blocks))


def build_generation_messages(spec: FeatureSpec, session: Session,
                              refine_instruction: str = "") -> list[dict[str, str]]:
    ctx = session.context
    turn_pressure = (
        "The conversational turn budget is exhausted. Generate the best possible deliverable "
        "from what is known and list every gap explicitly under assumptions."
        if session.turns_left <= 1 else
        "Generate the deliverable now from the captured context."
    )
    previous = ""
    if refine_instruction and session.final_markdown:
        previous = (
            "\n\nPREVIOUS VERSION (revise it, keep what works):\n\"\"\"\n"
            f"{session.final_markdown[:7000]}\n\"\"\"\n"
            f"USER REFINEMENT REQUEST: {refine_instruction}\n"
            "Apply the refinement and return the FULL revised deliverable, not a diff."
        )

    system = "\n\n".join([
        BASE_IDENTITY,
        spec.system_prompt,
        "You never publish, send, launch, spend budget or modify external systems. "
        "You produce plans, drafts, analysis and recommendations only.",
    ])

    user = "\n\n".join([
        f"ACTIVE WORKFLOW: {spec.title}",
        f"MARKETING CONTEXT (captured from the user):\n{spec.context_block(ctx)}",
        web_evidence_block(session) if spec.uses_web else "",
        f"TASK INSTRUCTIONS:\n{spec.instructions}",
        turn_pressure,
        f"Return a single JSON object matching this schema:\n{schema_hint(spec.output_model)}",
        previous,
    ]).strip()

    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
