from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.common import bullets, h, join, numbered, para


class EmailMessage(BaseModel):
    position: int = 1
    purpose: str = ""
    send_timing: str = ""
    subject_line: str = ""
    alternative_subject_lines: list[str] = Field(default_factory=list)
    preview_text: str = ""
    body: str = ""
    cta: str = ""
    personalization: list[str] = Field(default_factory=list)
    notes: str = ""

    def to_markdown(self) -> str:
        return join([
            h(3, f"Email {self.position} — {self.purpose or 'Message'}"),
            f"_Send timing: {self.send_timing or 'not specified'}_",
            f"**Subject:** {self.subject_line or '—'}",
            f"**Preview text:** {self.preview_text or '—'}",
            "**Body:**\n\n" + para(self.body),
            f"**CTA:** {self.cta or '—'}",
            "**Alternative subject lines:**\n" + bullets(self.alternative_subject_lines),
            "**Personalization:**\n" + bullets(self.personalization),
            (f"> {self.notes}" if self.notes else ""),
        ])


class EmailCampaign(BaseModel):
    campaign_name: str = ""
    email_type: str = ""
    objective: str = ""
    audience: str = ""
    offer: str = ""
    tone_of_voice: str = ""
    sequence_structure: list[str] = Field(default_factory=list)
    emails: list[EmailMessage] = Field(default_factory=list)
    ab_test_ideas: list[str] = Field(default_factory=list)
    deliverability_tips: list[str] = Field(default_factory=list)
    personalization_recommendations: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)

    def to_markdown(self) -> str:
        header = "\n".join([
            f"- Type: {self.email_type or '—'}",
            f"- Objective: {self.objective or '—'}",
            f"- Audience: {self.audience or '—'}",
            f"- Offer: {self.offer or '—'}",
            f"- Tone: {self.tone_of_voice or '—'}",
        ])
        return join([
            h(1, f"Email Campaign — {self.campaign_name or 'Untitled'}"),
            header,
            h(2, "Sequence Structure") + "\n" + numbered(self.sequence_structure),
            h(2, "Emails") + "\n" + join(
                [e.to_markdown() for e in self.emails] or ["_No emails generated._"]),
            h(2, "A/B Test Ideas") + "\n" + bullets(self.ab_test_ideas),
            h(2, "Personalization Recommendations") + "\n" + bullets(self.personalization_recommendations),
            h(2, "Deliverability Tips") + "\n" + bullets(self.deliverability_tips),
            h(2, "Assumptions") + "\n" + bullets(self.assumptions),
            h(2, "Next Actions") + "\n" + numbered(self.next_actions),
            "> Drafts only — this agent never sends email.",
        ])
