from app.features.base import FeatureSpec
from app.models.competitor import CompetitorAnalysisReport
from app.prompts.competitor import COMPETITOR_INSTRUCTIONS, COMPETITOR_SYSTEM

SPEC = FeatureSpec(
    key="competitor_analysis",
    title="Competitor Analysis",
    icon="🕵️",
    tagline="Competitive marketing intelligence + Opportunity Finder",
    description=("Compares positioning, messaging, offers, CTAs and content themes, then finds "
                 "the gaps you can exploit. Observed and inferred claims are kept separate."),
    deliverable="competitive analysis",
    system_prompt=COMPETITOR_SYSTEM,
    instructions=COMPETITOR_INSTRUCTIONS,
    output_model=CompetitorAnalysisReport,
    required_fields=("product_or_service", "competitors"),
    optional_fields=("competitor_urls", "website_url", "market", "geography",
                     "comparison_focus", "differentiators", "target_audience",
                     "positioning", "company_name"),
    questions={
        "product_or_service": "Which company or product are you analyzing?",
        "competitors": "Who are your main competitors?",
        "competitor_urls": "Share competitor URLs and I'll read their live messaging.",
        "market": "Which market or segment are you competing in?",
        "comparison_focus": "What should I compare — positioning, messaging, offers, content "
                            "or SEO?",
        "differentiators": "What do you believe makes you different?",
        "target_audience": "Who are you both selling to?",
    },
    opening_question=("Which company or product are you analyzing, and who are the "
                      "competitors? URLs help me read their real messaging."),
    uses_web=True,
    examples=(
        "We sell an AI CRM; compare us to HubSpot and Pipedrive on messaging and offers.",
        "Analyze https://competitor.com positioning versus ours for UK SMBs.",
    ),
)
