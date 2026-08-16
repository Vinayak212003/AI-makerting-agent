from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.common import bullets, h, join, numbered, para, table


class CompetitorProfile(BaseModel):
    name: str = ""
    url: str = ""
    positioning: str = ""
    value_proposition: str = ""
    primary_messaging: list[str] = Field(default_factory=list)
    offers: list[str] = Field(default_factory=list)
    ctas: list[str] = Field(default_factory=list)
    content_themes: list[str] = Field(default_factory=list)
    observed_strengths: list[str] = Field(default_factory=list)
    observed_weaknesses: list[str] = Field(default_factory=list)
    evidence_type: str = "inferred"   # observed | inferred


class Opportunity(BaseModel):
    opportunity: str = ""
    type: str = ""                    # competitors_do_we_dont | nobody_does | underserved
    rationale: str = ""
    suggested_action: str = ""


class CompetitorAnalysisReport(BaseModel):
    market_summary: str = ""
    competitors: list[CompetitorProfile] = Field(default_factory=list)
    positioning_comparison: list[str] = Field(default_factory=list)
    messaging_comparison: list[str] = Field(default_factory=list)
    content_observations: list[str] = Field(default_factory=list)
    seo_opportunities: list[str] = Field(default_factory=list)
    competitor_strengths: list[str] = Field(default_factory=list)
    competitor_weaknesses: list[str] = Field(default_factory=list)
    our_potential_advantages: list[str] = Field(default_factory=list)
    market_gaps: list[str] = Field(default_factory=list)
    opportunity_finder: list[Opportunity] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    observed_vs_inferred: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)

    def to_markdown(self) -> str:
        profiles = [
            join([
                h(3, f"{c.name} ({c.evidence_type})"),
                f"_{c.url}_" if c.url else "",
                f"- Positioning: {c.positioning or '—'}",
                f"- Value proposition: {c.value_proposition or '—'}",
                "**Messaging**\n" + bullets(c.primary_messaging),
                "**Offers**\n" + bullets(c.offers),
                "**CTAs**\n" + bullets(c.ctas),
                "**Content themes**\n" + bullets(c.content_themes),
                "**Strengths**\n" + bullets(c.observed_strengths),
                "**Weaknesses**\n" + bullets(c.observed_weaknesses),
            ])
            for c in self.competitors
        ]
        return join([
            h(1, "Competitive Marketing Intelligence"),
            para(self.market_summary),
            h(2, "1. Competitor Overview") + "\n" + join(profiles or ["_No competitors profiled._"]),
            h(2, "2. Positioning Comparison") + "\n" + bullets(self.positioning_comparison),
            h(2, "3. Messaging Comparison") + "\n" + bullets(self.messaging_comparison),
            h(2, "4. Content Observations") + "\n" + bullets(self.content_observations),
            h(2, "5. SEO Opportunities") + "\n" + bullets(self.seo_opportunities),
            h(2, "6. Competitor Strengths") + "\n" + bullets(self.competitor_strengths),
            h(2, "7. Competitor Weaknesses") + "\n" + bullets(self.competitor_weaknesses),
            h(2, "8. Our Potential Advantages") + "\n" + bullets(self.our_potential_advantages),
            h(2, "9. Market Gaps") + "\n" + bullets(self.market_gaps),
            h(2, "10. Opportunity Finder") + "\n" + table(
                ["Opportunity", "Type", "Rationale", "Suggested action"],
                [[o.opportunity, o.type, o.rationale, o.suggested_action]
                 for o in self.opportunity_finder],
            ),
            h(2, "11. Recommended Marketing Actions") + "\n" + numbered(self.recommended_actions),
            h(2, "Observed vs Inferred") + "\n" + bullets(self.observed_vs_inferred),
            h(2, "Sources") + "\n" + bullets(self.sources, "_No pages retrieved; analysis is inferred._"),
            h(2, "Assumptions") + "\n" + bullets(self.assumptions),
            "> Only items marked **observed** were read from a retrieved page. Everything else is "
            "inference and must be verified before use in public claims.",
        ])
