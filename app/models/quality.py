from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.common import bullets, h, join


class QualityReport(BaseModel):
    passed: bool = True
    score: int = 80
    objective_met: bool = True
    feature_relevant: bool = True
    audience_reflected: bool = True
    tone_appropriate: bool = True
    fabrication_risk: bool = False
    assumptions_declared: bool = True
    actionable: bool = True
    issues: list[str] = Field(default_factory=list)
    missing_critical: list[str] = Field(default_factory=list)
    targeted_question: str = ""
    assumptions: list[str] = Field(default_factory=list)

    def to_markdown(self) -> str:
        verdict = "PASS" if self.passed else "NEEDS ATTENTION"
        return join([
            h(3, f"Quality check: {verdict} ({self.score}/100)"),
            h(4, "Issues") + "\n" + bullets(self.issues, "_No issues detected._"),
            h(4, "Assumptions") + "\n" + bullets(self.assumptions, "_None declared._"),
        ])
