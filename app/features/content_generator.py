from app.features.base import FeatureSpec
from app.models.content import ContentPackage
from app.prompts.content import CONTENT_INSTRUCTIONS, CONTENT_SYSTEM

SPEC = FeatureSpec(
    key="content_generator",
    title="Content Generator",
    icon="✍️",
    tagline="Channel-native, funnel-aware marketing content",
    description=("Generates LinkedIn posts, captions, blogs, landing page copy, ads, video "
                 "scripts, carousels and more — plus repurposing into other formats."),
    deliverable="content package",
    system_prompt=CONTENT_SYSTEM,
    instructions=CONTENT_INSTRUCTIONS,
    output_model=ContentPackage,
    required_fields=("content_type", "target_audience", "primary_goal"),
    optional_fields=("channel", "funnel_stage", "tone_of_voice", "product_or_service",
                     "value_proposition", "offer", "cta", "source_content",
                     "repurpose_targets", "differentiators", "company_name"),
    questions={
        "content_type": "What type of content do you need (LinkedIn post, blog, ad copy, "
                        "landing page, video script, carousel…)?",
        "target_audience": "Who is this content for?",
        "primary_goal": "What should this content achieve?",
        "channel": "Which channel or platform is it going on?",
        "funnel_stage": "Which funnel stage — awareness (TOFU), consideration (MOFU) or "
                        "conversion (BOFU)?",
        "tone_of_voice": "Which brand voice should I use — professional, conversational, "
                         "premium, bold, technical, friendly or minimal?",
        "product_or_service": "What product or service is this about?",
        "value_proposition": "What's the core value proposition or main benefit?",
        "offer": "Is there an offer or CTA the content should drive to?",
        "source_content": "Paste the source content you want repurposed (if any).",
        "repurpose_targets": "Which formats should I repurpose this into?",
    },
    opening_question=("What content do you need, and who is it for? (e.g. “a LinkedIn post for "
                      "SaaS founders about our new AI CRM”)"),
    uses_web=False,
    examples=(
        "A LinkedIn post for early-stage SaaS founders, TOFU, conversational tone.",
        "Repurpose our long-form article into a LinkedIn post, IG caption and video script.",
    ),
)
