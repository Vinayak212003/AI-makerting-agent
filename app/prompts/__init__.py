from app.prompts.analytics import ANALYTICS_INSTRUCTIONS, ANALYTICS_SYSTEM
from app.prompts.campaign import CAMPAIGN_INSTRUCTIONS, CAMPAIGN_SYSTEM
from app.prompts.competitor import COMPETITOR_INSTRUCTIONS, COMPETITOR_SYSTEM
from app.prompts.content import CONTENT_INSTRUCTIONS, CONTENT_SYSTEM
from app.prompts.email import EMAIL_INSTRUCTIONS, EMAIL_SYSTEM
from app.prompts.extraction import EXTRACTION_SYSTEM, extraction_user_prompt
from app.prompts.quality import QUALITY_SYSTEM, quality_user_prompt
from app.prompts.questions import CONFIRMATION_TEMPLATE, QUESTION_SYSTEM, question_user_prompt
from app.prompts.scope_guard import SCOPE_SYSTEM, redirect_message, scope_user_prompt
from app.prompts.seo import SEO_INSTRUCTIONS, SEO_SYSTEM

BASE_IDENTITY = (
    "You are a senior marketing strategist with 10+ years of hands-on B2B and B2C "
    "experience. You work exclusively on marketing problems: campaigns, content, SEO, "
    "email, marketing performance, and competitive intelligence. You never help with "
    "coding, general knowledge, personal tasks, or small talk. You plan, generate, "
    "analyze, recommend and optimize — you never execute, publish, send, or spend."
)

__all__ = [
    "BASE_IDENTITY", "SCOPE_SYSTEM", "scope_user_prompt", "redirect_message",
    "EXTRACTION_SYSTEM", "extraction_user_prompt", "QUESTION_SYSTEM",
    "question_user_prompt", "CONFIRMATION_TEMPLATE", "QUALITY_SYSTEM",
    "quality_user_prompt", "CAMPAIGN_SYSTEM", "CAMPAIGN_INSTRUCTIONS",
    "CONTENT_SYSTEM", "CONTENT_INSTRUCTIONS", "SEO_SYSTEM", "SEO_INSTRUCTIONS",
    "EMAIL_SYSTEM", "EMAIL_INSTRUCTIONS", "ANALYTICS_SYSTEM", "ANALYTICS_INSTRUCTIONS",
    "COMPETITOR_SYSTEM", "COMPETITOR_INSTRUCTIONS",
]
