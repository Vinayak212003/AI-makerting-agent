from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.common import bullets, h, join, para


class ContentBrief(BaseModel):
    objective: str = ""
    audience: str = ""
    funnel_stage: str = ""
    key_message: str = ""
    value_proposition: str = ""
    tone_of_voice: str = ""
    keywords: list[str] = Field(default_factory=list)
    do_not_say: list[str] = Field(default_factory=list)


class ContentPiece(BaseModel):
    content_type: str = ""
    channel: str = ""
    funnel_stage: str = ""
    headline: str = ""
    hook: str = ""
    body: str = ""
    cta: str = ""
    hashtags: list[str] = Field(default_factory=list)
    notes: str = ""

    def to_markdown(self, index: int | None = None) -> str:
        label = self.headline or self.content_type or "Content piece"
        title = f"{index}. {label}" if index else label
        meta = " · ".join(x for x in [self.content_type, self.channel, self.funnel_stage] if x)
        parts = [h(3, title)]
        if meta:
            parts.append(f"_{meta}_")
        if self.hook:
            parts.append(f"**Hook:** {self.hook}")
        parts.append(para(self.body))
        if self.cta:
            parts.append(f"**CTA:** {self.cta}")
        if self.hashtags:
            parts.append(" ".join(f"#{t.lstrip('#')}" for t in self.hashtags))
        if self.notes:
            parts.append(f"> {self.notes}")
        return join(parts)


class ContentPackage(BaseModel):
    brief: ContentBrief = Field(default_factory=ContentBrief)
    primary_pieces: list[ContentPiece] = Field(default_factory=list)
    variations: list[ContentPiece] = Field(default_factory=list)
    repurposed_assets: list[ContentPiece] = Field(default_factory=list)
    distribution_tips: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)

    def to_markdown(self) -> str:
        b = self.brief
        brief_block = "\n".join([
            f"- Objective: {b.objective or '—'}",
            f"- Audience: {b.audience or '—'}",
            f"- Funnel stage: {b.funnel_stage or '—'}",
            f"- Key message: {b.key_message or '—'}",
            f"- Value proposition: {b.value_proposition or '—'}",
            f"- Tone of voice: {b.tone_of_voice or '—'}",
            f"- Keywords: {', '.join(b.keywords) or '—'}",
            f"- Avoid: {', '.join(b.do_not_say) or '—'}",
        ])
        return join([
            h(1, "Content Package"),
            h(2, "Content Brief") + "\n" + brief_block,
            h(2, "Primary Content") + "\n" + join(
                [p.to_markdown(i) for i, p in enumerate(self.primary_pieces, 1)]
                or ["_No primary content generated._"]),
            h(2, "Variations") + "\n" + join(
                [p.to_markdown() for p in self.variations] or ["_No variations._"]),
            h(2, "Repurposed Assets") + "\n" + join(
                [p.to_markdown() for p in self.repurposed_assets] or ["_No repurposing requested._"]),
            h(2, "Distribution Tips") + "\n" + bullets(self.distribution_tips),
            h(2, "Assumptions") + "\n" + bullets(self.assumptions),
            h(2, "Next Actions") + "\n" + bullets(self.next_actions),
        ])
