from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.common import bullets, h, join, numbered, para, table


class KeywordItem(BaseModel):
    keyword: str = ""
    intent: str = ""              # informational | commercial | transactional | navigational
    priority: str = ""            # high | medium | low
    rationale: str = ""


class KeywordCluster(BaseModel):
    cluster_name: str = ""
    pillar_topic: str = ""
    keywords: list[str] = Field(default_factory=list)
    suggested_content: list[str] = Field(default_factory=list)


class SEOContentBrief(BaseModel):
    working_title: str = ""
    target_keyword: str = ""
    search_intent: str = ""
    outline: list[str] = Field(default_factory=list)
    target_length: str = ""
    internal_links: list[str] = Field(default_factory=list)


class OnPageSEO(BaseModel):
    seo_title: str = ""
    meta_description: str = ""
    h1: str = ""
    h2_structure: list[str] = Field(default_factory=list)
    url_slug: str = ""
    keyword_placement: list[str] = Field(default_factory=list)
    internal_linking: list[str] = Field(default_factory=list)


class OptimizationFinding(BaseModel):
    area: str = ""                # intent | structure | coverage | readability | keywords
    observation: str = ""
    severity: str = ""            # high | medium | low
    recommendation: str = ""


class SEOReport(BaseModel):
    focus_topic: str = ""
    search_intent_summary: str = ""
    primary_keywords: list[KeywordItem] = Field(default_factory=list)
    secondary_keywords: list[KeywordItem] = Field(default_factory=list)
    long_tail_keywords: list[KeywordItem] = Field(default_factory=list)
    keyword_clusters: list[KeywordCluster] = Field(default_factory=list)
    pillar_topics: list[str] = Field(default_factory=list)
    content_gaps: list[str] = Field(default_factory=list)
    content_opportunities: list[str] = Field(default_factory=list)
    content_briefs: list[SEOContentBrief] = Field(default_factory=list)
    on_page: OnPageSEO = Field(default_factory=OnPageSEO)
    optimization_findings: list[OptimizationFinding] = Field(default_factory=list)
    analyzed_urls: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)

    @staticmethod
    def _kw_table(items: list[KeywordItem]) -> str:
        return table(["Keyword", "Intent", "Priority", "Why"],
                     [[k.keyword, k.intent, k.priority, k.rationale] for k in items])

    def to_markdown(self) -> str:
        p = self.on_page
        onpage_block = "\n".join([
            f"- SEO title: {p.seo_title or '—'}",
            f"- Meta description: {p.meta_description or '—'}",
            f"- H1: {p.h1 or '—'}",
            f"- URL slug: {p.url_slug or '—'}",
        ])
        return join([
            h(1, f"SEO Strategy & Content Optimization — {self.focus_topic or 'Report'}"),
            h(2, "Search Intent Summary") + "\n" + para(self.search_intent_summary),
            h(2, "A. Keyword Intelligence"),
            h(3, "Primary keywords") + "\n" + self._kw_table(self.primary_keywords),
            h(3, "Secondary keywords") + "\n" + self._kw_table(self.secondary_keywords),
            h(3, "Long-tail keywords") + "\n" + self._kw_table(self.long_tail_keywords),
            h(3, "Keyword clusters") + "\n" + join([
                f"**{c.cluster_name}** (pillar: {c.pillar_topic or '—'})\n\n"
                f"- Keywords: {', '.join(c.keywords) or '—'}\n{bullets(c.suggested_content)}"
                for c in self.keyword_clusters
            ] or ["_No clusters provided._"]),
            h(2, "B. SEO Content Strategy"),
            h(3, "Pillar topics") + "\n" + bullets(self.pillar_topics),
            h(3, "Topic gaps") + "\n" + bullets(self.content_gaps),
            h(3, "Content opportunities") + "\n" + bullets(self.content_opportunities),
            h(3, "Content briefs") + "\n" + join([
                f"**{b.working_title}** — target: `{b.target_keyword}` · intent: {b.search_intent} "
                f"· length: {b.target_length}\n\n{numbered(b.outline)}\n\n"
                f"Internal links: {', '.join(b.internal_links) or '—'}"
                for b in self.content_briefs
            ] or ["_No briefs provided._"]),
            h(2, "C. On-page SEO") + "\n" + onpage_block,
            h(3, "H2 structure") + "\n" + numbered(p.h2_structure),
            h(3, "Keyword placement") + "\n" + bullets(p.keyword_placement),
            h(3, "Internal linking") + "\n" + bullets(p.internal_linking),
            h(2, "D. Content Optimization Findings") + "\n" + table(
                ["Area", "Observation", "Severity", "Recommendation"],
                [[f.area, f.observation, f.severity, f.recommendation]
                 for f in self.optimization_findings],
            ),
            h(2, "Analyzed URLs") + "\n" + bullets(self.analyzed_urls, "_No pages retrieved._"),
            h(2, "Assumptions") + "\n" + bullets(self.assumptions),
            h(2, "Next Actions") + "\n" + numbered(self.next_actions),
            "> Keyword volumes/difficulty are qualitative estimates. Validate in a keyword tool "
            "before committing budget.",
        ])
