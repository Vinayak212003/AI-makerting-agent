from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.common import bullets, h, join, numbered, para, table


class FunnelStagePlan(BaseModel):
    stage: str = ""              # TOFU / MOFU / BOFU
    goal: str = ""
    tactics: list[str] = Field(default_factory=list)
    key_metric: str = ""


class ChannelPlan(BaseModel):
    channel: str = ""
    role: str = ""
    funnel_stage: str = ""
    recommended_actions: list[str] = Field(default_factory=list)
    budget_share: str = ""


class CampaignPhase(BaseModel):
    name: str = ""
    duration: str = ""
    objective: str = ""
    key_activities: list[str] = Field(default_factory=list)


class ContentRequirement(BaseModel):
    asset: str = ""
    channel: str = ""
    funnel_stage: str = ""
    purpose: str = ""
    quantity: str = ""


class TimelineItem(BaseModel):
    period: str = ""
    milestones: list[str] = Field(default_factory=list)


class KPITarget(BaseModel):
    metric: str = ""
    target: str = ""
    why_it_matters: str = ""


class CampaignRisk(BaseModel):
    risk: str = ""
    impact: str = ""
    mitigation: str = ""


class CampaignPlan(BaseModel):
    campaign_name: str = ""
    campaign_objective: str = ""
    target_audience: str = ""
    customer_problem: str = ""
    positioning: str = ""
    core_message: str = ""
    campaign_theme: str = ""
    funnel_strategy: list[FunnelStagePlan] = Field(default_factory=list)
    recommended_channels: list[ChannelPlan] = Field(default_factory=list)
    campaign_phases: list[CampaignPhase] = Field(default_factory=list)
    content_requirements: list[ContentRequirement] = Field(default_factory=list)
    timeline: list[TimelineItem] = Field(default_factory=list)
    kpis: list[KPITarget] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    risks: list[CampaignRisk] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)

    def to_markdown(self) -> str:
        return join([
            h(1, f"Campaign Plan — {self.campaign_name or 'Untitled Campaign'}"),
            h(2, "1. Campaign Objective") + "\n" + para(self.campaign_objective),
            h(2, "2. Target Audience") + "\n" + para(self.target_audience),
            h(2, "3. Customer Problem") + "\n" + para(self.customer_problem),
            h(2, "4. Positioning") + "\n" + para(self.positioning),
            h(2, "5. Core Message") + "\n" + para(self.core_message),
            h(2, "6. Campaign Theme") + "\n" + para(self.campaign_theme),
            h(2, "7. Funnel Strategy") + "\n" + table(
                ["Stage", "Goal", "Tactics", "Key metric"],
                [[f.stage, f.goal, "; ".join(f.tactics), f.key_metric] for f in self.funnel_strategy],
            ),
            h(2, "8. Recommended Channels") + "\n" + table(
                ["Channel", "Role", "Funnel stage", "Actions", "Budget share"],
                [[c.channel, c.role, c.funnel_stage, "; ".join(c.recommended_actions), c.budget_share]
                 for c in self.recommended_channels],
            ),
            h(2, "9. Campaign Phases") + "\n" + join([
                f"**{p.name}** ({p.duration})\n\n{para(p.objective)}\n\n{bullets(p.key_activities)}"
                for p in self.campaign_phases
            ] or ["_No phases provided._"]),
            h(2, "10. Content Requirements") + "\n" + table(
                ["Asset", "Channel", "Funnel stage", "Purpose", "Qty"],
                [[c.asset, c.channel, c.funnel_stage, c.purpose, c.quantity]
                 for c in self.content_requirements],
            ),
            h(2, "11. Timeline") + "\n" + join([
                f"**{t.period}**\n\n{bullets(t.milestones)}" for t in self.timeline
            ] or ["_No timeline provided._"]),
            h(2, "12. KPIs") + "\n" + table(
                ["Metric", "Target", "Why it matters"],
                [[k.metric, k.target, k.why_it_matters] for k in self.kpis],
            ),
            h(2, "13. Dependencies") + "\n" + numbered(self.dependencies),
            h(2, "14. Assumptions") + "\n" + bullets(self.assumptions),
            h(2, "15. Risks") + "\n" + table(
                ["Risk", "Impact", "Mitigation"],
                [[r.risk, r.impact, r.mitigation] for r in self.risks],
            ),
            h(2, "16. Recommended Next Actions") + "\n" + numbered(self.next_actions),
            "> This plan is a recommendation only. The agent does not launch, publish, or spend anything.",
        ])
