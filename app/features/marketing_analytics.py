from app.features.base import FeatureSpec
from app.models.analytics import MarketingAnalyticsReport
from app.prompts.analytics import ANALYTICS_INSTRUCTIONS, ANALYTICS_SYSTEM

SPEC = FeatureSpec(
    key="marketing_analytics",
    title="Marketing Analytics",
    icon="📊",
    tagline="What happened → why → what to do next",
    description=("Interprets campaign, content, email and SEO metrics you paste or upload, and "
                 "converts them into prioritized actions and experiments."),
    deliverable="analytics report",
    system_prompt=ANALYTICS_SYSTEM,
    instructions=ANALYTICS_INSTRUCTIONS,
    output_model=MarketingAnalyticsReport,
    required_fields=("analytics_scope", "metrics_data"),
    optional_fields=("primary_goal", "timeframe", "benchmarks", "target_audience", "channels",
                     "previous_campaign_results", "budget", "company_name"),
    questions={
        "analytics_scope": "What are we analyzing — a campaign, content, email, SEO or paid ads?",
        "metrics_data": "Paste your metrics or upload a CSV (impressions, clicks, CTR, leads, "
                        "spend, conversions, open rate…).",
        "primary_goal": "What was the goal these numbers were supposed to deliver?",
        "timeframe": "What period does this data cover?",
        "benchmarks": "Any benchmarks or targets to compare against?",
        "channels": "Which channels does this data come from?",
        "previous_campaign_results": "How did previous campaigns perform, for comparison?",
    },
    opening_question=("What performance data do you want interpreted? Paste your metrics or "
                      "upload a CSV in the sidebar, and tell me what it covers."),
    uses_web=False,
    examples=(
        "LinkedIn ads: 120k impressions, 1.2k clicks, 38 leads, $4,200 spend, 30 days.",
        "Email campaign: 42% open rate, 3.1% CTR, 0.8% conversion, 12k sends.",
    ),
)
