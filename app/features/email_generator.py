from app.features.base import FeatureSpec
from app.models.email import EmailCampaign
from app.prompts.email import EMAIL_INSTRUCTIONS, EMAIL_SYSTEM

SPEC = FeatureSpec(
    key="email_generator",
    title="Email Generator",
    icon="✉️",
    tagline="Marketing emails & multi-step sequences",
    description=("Welcome, launch, promo, newsletter, nurture, follow-up, re-engagement, "
                 "onboarding and retention emails — single sends or full sequences."),
    deliverable="email campaign",
    system_prompt=EMAIL_SYSTEM,
    instructions=EMAIL_INSTRUCTIONS,
    output_model=EmailCampaign,
    required_fields=("email_type", "primary_goal", "target_audience"),
    optional_fields=("offer", "cta", "tone_of_voice", "sequence_length", "value_proposition",
                     "send_timing", "buying_stage", "product_or_service", "company_name"),
    questions={
        "email_type": "What kind of email do you need (welcome, launch, promo, newsletter, "
                      "nurture, follow-up, re-engagement, onboarding, retention)?",
        "primary_goal": "What should this email or sequence achieve?",
        "target_audience": "Who's receiving it?",
        "offer": "What's the offer or main value being communicated?",
        "cta": "What's the primary call to action?",
        "tone_of_voice": "Which tone should I write in?",
        "sequence_length": "Single email or a sequence? If a sequence, how many emails?",
        "buying_stage": "Where are these recipients in their buying journey?",
        "send_timing": "How should the emails be spaced out?",
    },
    opening_question=("What email do you need, and what should it achieve? (e.g. “a 5-email "
                      "nurture sequence for trial users who haven't converted”)"),
    uses_web=False,
    examples=(
        "5-email nurture sequence for SaaS founders who downloaded our CRM guide.",
        "Product launch email for existing customers, premium tone, book-a-demo CTA.",
    ),
)
