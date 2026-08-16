from app.features.base import FeatureSpec
from app.models.seo import SEOReport
from app.prompts.seo import SEO_INSTRUCTIONS, SEO_SYSTEM

SPEC = FeatureSpec(
    key="seo_generator",
    title="SEO Generator",
    icon="🔍",
    tagline="SEO strategy & content optimization — not just keywords",
    description=("Keyword intelligence, clusters and intent; pillar/cluster content strategy; "
                 "on-page SEO; and optimization of an existing page or URL."),
    deliverable="SEO strategy report",
    system_prompt=SEO_SYSTEM,
    instructions=SEO_INSTRUCTIONS,
    output_model=SEOReport,
    required_fields=("seo_focus", "target_audience"),
    optional_fields=("website_url", "target_keywords", "product_or_service", "geography",
                     "existing_content", "competitors", "primary_goal", "company_name"),
    questions={
        "seo_focus": "What topic, page or business do you want to rank for?",
        "target_audience": "Who are you trying to reach with search?",
        "website_url": "What's the page or website URL? (Optional — I'll analyze it if you "
                       "share one.)",
        "target_keywords": "Any keywords you already target or want to win?",
        "geography": "Which country or region should the SEO target?",
        "existing_content": "Paste existing content if you'd like it optimized.",
        "competitors": "Which sites currently outrank you?",
        "primary_goal": "What should this SEO work achieve — traffic, leads, or sales?",
    },
    opening_question=("What topic, page or website do you want to improve in search? "
                      "You can paste a URL or content to optimize."),
    uses_web=True,
    examples=(
        "Rank our AI CRM site for SaaS sales automation terms in the US.",
        "Optimize https://example.com/pricing for commercial-intent keywords.",
    ),
)
