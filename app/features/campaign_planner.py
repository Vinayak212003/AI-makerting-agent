from app.features.base import FeatureSpec
from app.models.campaign import CampaignPlan
from app.prompts.campaign import CAMPAIGN_INSTRUCTIONS, CAMPAIGN_SYSTEM

SPEC = FeatureSpec(
    key="campaign_planner",
    title="Campaign Planner",
    icon="🎯",
    tagline="Objective → structured, executable campaign plan",
    description=("Turns a marketing or business objective into a full campaign plan: "
                 "positioning, funnel strategy, channels, phases, content, KPIs, "
                 "dependencies and risks."),
    deliverable="campaign plan",
    system_prompt=CAMPAIGN_SYSTEM,
    instructions=CAMPAIGN_INSTRUCTIONS,
    output_model=CampaignPlan,
    required_fields=("primary_goal", "product_or_service", "target_audience"),
    optional_fields=("geography", "channels", "timeline", "budget", "offer",
                     "differentiators", "constraints", "company_name", "kpi_targets"),
    questions={
        "primary_goal": "What are you trying to achieve with this campaign?",
        "product_or_service": "What product or service are you promoting?",
        "target_audience": "Who is the target audience?",
        "geography": "Which market or geography are you targeting?",
        "channels": "Which channels are you considering?",
        "timeline": "What's the campaign timeline?",
        "budget": "What budget do you have available (a rough range is fine)?",
        "offer": "Is there a specific offer or promotion behind this campaign?",
        "differentiators": "What makes your offering different from the alternatives?",
        "constraints": "Any constraints I should plan around (team, tools, compliance)?",
    },
    opening_question="What are you trying to achieve with this campaign?",
    uses_web=False,
    examples=(
        "We're launching an AI CRM for early-stage SaaS companies in the US and want "
        "qualified leads from LinkedIn over the next 30 days.",
        "Drive trial signups for our project management tool in the UK, budget £8k, 6 weeks.",
    ),
)
