from app.features.registry import get_feature
from app.models.seo import KeywordItem, SEOReport
from app.services.firecrawl_client import FirecrawlError, validate_url


def test_seo_url_is_captured_from_message(manager):
    session = manager.start_session("seo_generator")
    manager.send_message(session.session_id, "Optimize https://example.com/pricing for SEO")
    assert manager.get(session.session_id).context.website_url == "https://example.com/pricing"


def test_seo_report_covers_all_four_areas():
    markdown = SEOReport(focus_topic="AI CRM",
                         primary_keywords=[KeywordItem(keyword="ai crm", intent="commercial",
                                                       priority="high")]).to_markdown()
    for section in ["Keyword Intelligence", "SEO Content Strategy", "On-page SEO",
                    "Content Optimization Findings"]:
        assert section in markdown


def test_url_validation_rejects_internal_targets():
    for bad in ["http://localhost:8000", "ftp://example.com", "not a url"]:
        try:
            validate_url(bad)
        except FirecrawlError:
            continue
        raise AssertionError(f"expected rejection for {bad}")
    assert validate_url("example.com").startswith("https://")


def test_seo_feature_declares_web_usage():
    assert get_feature("seo_generator").uses_web is True
