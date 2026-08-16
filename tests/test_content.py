from app.features.registry import get_feature
from app.models.content import ContentPackage, ContentPiece
from app.models.context import MarketingContext


def test_content_requires_type_audience_and_goal():
    spec = get_feature("content_generator")
    ctx = MarketingContext(content_type="LinkedIn post")
    assert set(spec.missing_required(ctx)) == {"target_audience", "primary_goal"}
    ctx.apply_updates({"target_audience": "SaaS founders", "primary_goal": "awareness"})
    assert spec.is_ready(ctx)


def test_repurposing_context_is_captured(manager, fake_llm):
    fake_llm.queue_extraction({"content_type": "blog repurposing",
                               "target_audience": "marketers", "primary_goal": "reach",
                               "repurpose_targets": ["LinkedIn post", "Instagram caption"],
                               "source_content": "Long article about AI CRMs"})
    session = manager.start_session("content_generator")
    manager.send_message(session.session_id, "Repurpose our AI CRM article for social")
    ctx = manager.get(session.session_id).context
    assert "LinkedIn post" in ctx.repurpose_targets and ctx.source_content


def test_content_package_markdown():
    package = ContentPackage(primary_pieces=[ContentPiece(
        content_type="LinkedIn post", channel="LinkedIn", funnel_stage="TOFU",
        headline="Stop losing deals", body="Body text", cta="Book a demo",
        hashtags=["saas"])])
    markdown = package.to_markdown()
    assert "Content Brief" in markdown and "Stop losing deals" in markdown and "#saas" in markdown
