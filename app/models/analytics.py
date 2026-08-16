from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.common import bullets, h, join, numbered, para, table


class MetricObservation(BaseModel):
    metric: str = ""
    value: str = ""
    context_or_benchmark: str = ""
    verdict: str = ""             # strong | acceptable | weak | unknown


class Anomaly(BaseModel):
    observation: str = ""
    possible_cause: str = ""
    confidence: str = ""          # high | medium | low


class Recommendation(BaseModel):
    action: str = ""
    rationale: str = ""
    expected_impact: str = ""
    effort: str = ""
    priority: str = ""


class Experiment(BaseModel):
    hypothesis: str = ""
    test_design: str = ""
    primary_metric: str = ""
    duration: str = ""


class MarketingAnalyticsReport(BaseModel):
    executive_summary: str = ""
    performance_overview: list[MetricObservation] = Field(default_factory=list)
    what_happened: list[str] = Field(default_factory=list)
    why_it_likely_happened: list[str] = Field(default_factory=list)
    strongest_areas: list[str] = Field(default_factory=list)
    weakest_areas: list[str] = Field(default_factory=list)
    anomalies: list[Anomaly] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)
    recommended_actions: list[Recommendation] = Field(default_factory=list)
    suggested_experiments: list[Experiment] = Field(default_factory=list)
    assumptions_and_missing_data: list[str] = Field(default_factory=list)
    data_quality_notes: list[str] = Field(default_factory=list)

    def to_markdown(self) -> str:
        return join([
            h(1, "Marketing Analytics Report"),
            h(2, "1. Executive Summary") + "\n" + para(self.executive_summary),
            h(2, "2. Performance Overview") + "\n" + table(
                ["Metric", "Value", "Context / benchmark", "Verdict"],
                [[m.metric, m.value, m.context_or_benchmark, m.verdict]
                 for m in self.performance_overview],
            ),
            h(2, "3. What Happened") + "\n" + bullets(self.what_happened),
            h(2, "4. Why It Likely Happened") + "\n" + bullets(self.why_it_likely_happened),
            h(2, "5. Strongest Areas") + "\n" + bullets(self.strongest_areas),
            h(2, "6. Weakest Areas") + "\n" + bullets(self.weakest_areas),
            h(2, "7. Anomalies") + "\n" + table(
                ["Observation", "Possible cause", "Confidence"],
                [[a.observation, a.possible_cause, a.confidence] for a in self.anomalies],
            ),
            h(2, "8. Opportunities") + "\n" + bullets(self.opportunities),
            h(2, "9. Recommended Actions") + "\n" + table(
                ["Action", "Rationale", "Expected impact", "Effort", "Priority"],
                [[r.action, r.rationale, r.expected_impact, r.effort, r.priority]
                 for r in self.recommended_actions],
            ),
            h(2, "10. Suggested Experiments") + "\n" + table(
                ["Hypothesis", "Test design", "Primary metric", "Duration"],
                [[e.hypothesis, e.test_design, e.primary_metric, e.duration]
                 for e in self.suggested_experiments],
            ),
            h(2, "11. Assumptions / Missing Data") + "\n" + bullets(self.assumptions_and_missing_data),
            h(2, "Data Quality Notes") + "\n" + bullets(self.data_quality_notes),
            "> Every number above must come from data you supplied. Nothing is invented.",
        ])
